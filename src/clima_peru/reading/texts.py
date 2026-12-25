"""Downloads the open full text of a paper, as XML from Europe PMC or as a PDF."""

import html
import re
import threading

from collections.abc import Iterator, Sequence
from typing import Any
from xml.etree import ElementTree

import httpx2
import pypdfium2 as pdfium  # pyright: ignore[reportMissingTypeStubs]


EUROPE_PMC = "https://www.ebi.ac.uk/europepmc/webservices/rest"
AGENT = {"User-Agent": "Mozilla/5.0 (compatible; open-research-reader)"}
MAX_BYTES = 40_000_000
OK = 200

# Shorter than this is a cover page, a scan or a notice.
MIN_CHARACTERS = 6_000
# How many of the title's words the opening must hold to be the same paper.
TITLE_SHARE = 0.6
OPENING = 6_000

WORD = re.compile(r"\w{4,}")
PMC_PAGE = re.compile(r"ncbi\.nlm\.nih\.gov/(?:pmc/)?articles/(?:PMC)?(\d+)")
PDF_ADDRESS = re.compile(rb"""citation_pdf_url["'][^>]*?content=["']([^"']+)""")
PDF_ADDRESS_REVERSED = re.compile(rb"""content=["']([^"']+)["'][^>]*?citation_pdf_url""")
REFERENCES = re.compile(
    r"\n\s*(?:\d+\.?\s*)?(?:references|referencias(?: bibliogr[aá]ficas)?|bibliograf[ií]a"
    r"|literature cited|literatura citada)\s*\n",
    re.IGNORECASE,
)

# PDFium keeps global state, so one thread reads a document at a time.
_pdfium = threading.Lock()


def fetch_text(client: httpx2.Client, title: str, copies: Sequence[str]) -> str | None:
    """The body of the first readable copy, without its references."""
    for text in _texts(client, copies):
        if len(text) >= MIN_CHARACTERS and _is_same_paper(text, title):
            return _without_references(text)

    return None


def _texts(client: httpx2.Client, copies: Sequence[str]) -> Iterator[str]:
    in_pmc = dict.fromkeys(found[1] for each in copies if (found := PMC_PAGE.search(each)))
    for number in in_pmc:
        body = _download(client, f"{EUROPE_PMC}/PMC{number}/fullTextXML")
        if body:
            yield _xml_text(body)

    for url in copies:
        body = None if PMC_PAGE.search(url) else _download_pdf(client, url)
        if body:
            yield _pdf_text(body)


def _download_pdf(client: httpx2.Client, url: str) -> bytes | None:
    """The PDF at an address, or the one its page names for search engines."""
    body = _download(client, url)
    if body is None or _is_pdf(body):
        return body

    named = PDF_ADDRESS.search(body) or PDF_ADDRESS_REVERSED.search(body)
    if named is None:
        return None
    pdf = _download(client, html.unescape(named[1].decode(errors="replace")))
    return pdf if pdf and _is_pdf(pdf) else None


def _is_pdf(body: bytes) -> bool:
    return body.startswith(b"%PDF-")


def _download(client: httpx2.Client, url: str) -> bytes | None:
    try:
        with client.stream("GET", url, headers=AGENT, follow_redirects=True) as response:
            if response.status_code != OK:
                return None

            body = bytearray()
            for chunk in response.iter_bytes():
                body += chunk
                if len(body) > MAX_BYTES:
                    return None
            return bytes(body)
    except (httpx2.HTTPError, httpx2.InvalidURL, ValueError):
        # A server may redirect to something that is no address, which is a ValueError.
        return None


def _xml_text(body: bytes) -> str:
    try:
        root = ElementTree.fromstring(body)
    except ElementTree.ParseError:
        return ""

    parts = [root.find(".//article-title"), root.find(".//abstract"), root.find(".//body")]
    return "\n".join(block for part in parts if part is not None for block in _blocks(part))


def _blocks(part: ElementTree.Element) -> Iterator[str]:
    if part.tag == "article-title":
        yield " ".join("".join(part.itertext()).split())

    for block in part.iter():
        if block.tag in {"title", "p", "tr"}:
            separator = " " if block.tag == "tr" else ""
            yield " ".join(separator.join(block.itertext()).split())


def _pdf_text(body: bytes) -> str:
    with _pdfium:
        try:
            document: Any = pdfium.PdfDocument(body)
        except pdfium.PdfiumError:
            return ""
        try:
            pages = [page.get_textpage().get_text_bounded() for page in document]
        finally:
            document.close()

    return "\n".join(pages).replace("\r\n", "\n").replace("\x00", "")


def _is_same_paper(text: str, title: str) -> bool:
    words = set(WORD.findall(title.lower()))
    held = words & set(WORD.findall(text[:OPENING].lower()))
    return len(held) >= TITLE_SHARE * len(words)


def _without_references(text: str) -> str:
    # A heading in the first half is a table of contents, not the list itself.
    headings = [each.start() for each in REFERENCES.finditer(text) if each.start() > len(text) / 2]
    return text[: headings[0]] if headings else text
