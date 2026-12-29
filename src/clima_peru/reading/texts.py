"""Downloads the open full text of a paper, as XML from Europe PMC or as a PDF."""

import html
import re
import threading

from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import httpx2
import msgspec
import pypdfium2 as pdfium  # pyright: ignore[reportMissingTypeStubs]

from clima_peru.reading.dspace import file_addresses, files_address, item_address
from clima_peru.reading.scans import can_read_scans, common_share, is_garbled, read_scan


EUROPE_PMC = "https://www.ebi.ac.uk/europepmc/webservices/rest"
AGENT = {"User-Agent": "Mozilla/5.0 (compatible; open-research-reader)"}
MAX_BYTES = 40_000_000
OK = 200
# IMARPE's server does not send this public certificate, which links its own to a trusted root.
MISSING_CERTIFICATE = Path(__file__).with_name("sectigo-dv-r36.pem")

# Shorter than this is a cover page, a scan or a notice.
MIN_CHARACTERS = 6_000
# A person chose the PDFs they saved, so a complete one-page sheet counts.
MIN_SAVED_CHARACTERS = 1_500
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


class _Download(msgspec.Struct, frozen=True):
    # Where the redirects ended.
    url: str
    body: bytes


def open_client() -> httpx2.Client:
    certificates = httpx2.create_ssl_context()
    certificates.load_verify_locations(MISSING_CERTIFICATE)
    return httpx2.Client(timeout=httpx2.Timeout(30, connect=10), verify=certificates)


def fetch_text(client: httpx2.Client, title: str, copies: Sequence[str]) -> tuple[str | None, str]:
    """The body of the first readable copy, without its references, or why there is none."""
    web = _Web(client)
    rejected = ""
    for text in _texts(web, copies):
        rejected = _text_fault(text, title, MIN_CHARACTERS)
        if not rejected:
            return _without_references(text), ""

    if rejected:
        return None, rejected
    if web.refusals:
        return None, f"no copy opened: {'; '.join(web.refusals)}"
    return None, "no copy leads to a file"


def read_pdf(pdf: bytes, title: str) -> str | None:
    """The body of a PDF a person saved, without its references, when it has this title."""
    text = _pdf_text(pdf, scans=can_read_scans())
    return None if _text_fault(text, title, MIN_SAVED_CHARACTERS) else _without_references(text)


def _text_fault(text: str, title: str, shortest: int) -> str:
    """Why a text is not the study, or nothing."""
    if len(text) < shortest:
        return "the file is too short or has no text"
    if not _is_same_paper(text, title):
        return "the file does not open with the title"
    return ""


class _Web:
    """Opens addresses, and remembers the ones that gave nothing."""

    def __init__(self, client: httpx2.Client) -> None:
        self._client = client
        self.refusals: list[str] = []

    def download(self, url: str) -> bytes | None:
        found = self.open(url)
        return found and found.body

    def open(self, url: str) -> _Download | None:
        try:
            with self._client.stream("GET", url, headers=AGENT, follow_redirects=True) as response:
                if response.status_code != OK:
                    return self._refuse(url, str(response.status_code))

                body = bytearray()
                for chunk in response.iter_bytes():
                    body += chunk
                    if len(body) > MAX_BYTES:
                        return self._refuse(url, "too large")
                return _Download(str(response.url), bytes(body))
        except (httpx2.HTTPError, httpx2.InvalidURL, ValueError) as error:
            # A server may redirect to something that is no address, which is a ValueError.
            return self._refuse(url, type(error).__name__)

    def _refuse(self, url: str, reason: str) -> None:
        self.refusals.append(f"{url} {reason}")


def _texts(web: _Web, copies: Sequence[str]) -> Iterator[str]:
    in_pmc = dict.fromkeys(found[1] for each in copies if (found := PMC_PAGE.search(each)))
    for number in in_pmc:
        body = web.download(f"{EUROPE_PMC}/PMC{number}/fullTextXML")
        if body:
            yield _xml_text(body)

    for url in copies:
        if not PMC_PAGE.search(url):
            yield from _texts_at(web, url)


def _texts_at(web: _Web, url: str) -> Iterator[str]:
    """The text at an address, or those of the files its page leads to."""
    found = web.open(url)
    if found is None:
        return
    if _is_pdf(found.body):
        yield _pdf_text(found.body)
        return

    for address in _addresses_in(web, found):
        body = web.download(address)
        if body and _is_pdf(body):
            yield _pdf_text(body)
        elif body and address.endswith("/content"):
            yield body.decode(errors="replace")


def _addresses_in(web: _Web, page: _Download) -> Iterator[str]:
    """The PDF a page names for search engines, then the files its repository lists."""
    named = PDF_ADDRESS.search(page.body) or PDF_ADDRESS_REVERSED.search(page.body)
    if named:
        yield html.unescape(named[1].decode(errors="replace"))

    described = item_address(page.url, page.body)
    item = web.open(described) if described else page
    listed = item and files_address(item.url)
    listing = web.download(listed) if listed else None
    if listing:
        yield from file_addresses(listing, MAX_BYTES)


def _is_pdf(body: bytes) -> bool:
    return body.startswith(b"%PDF-")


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


def _pdf_text(body: bytes, *, scans: bool = False) -> str:
    """The text layer, or with `scans` the text on the page images when that is cleaner."""
    with _pdfium:
        try:
            document: Any = pdfium.PdfDocument(body)
        except pdfium.PdfiumError:
            return ""
        try:
            layer = "\n".join(page.get_textpage().get_text_bounded() for page in document)
            seen = read_scan(document) if scans and is_garbled(layer) else ""
        finally:
            document.close()

    return max(layer, seen, key=common_share).replace("\r\n", "\n").replace("\x00", "")


def _is_same_paper(text: str, title: str) -> bool:
    words = set(WORD.findall(title.lower()))
    held = words & set(WORD.findall(text[:OPENING].lower()))
    return len(held) >= TITLE_SHARE * len(words)


def _without_references(text: str) -> str:
    # A heading in the first half is a table of contents, not the list itself.
    headings = [each.start() for each in REFERENCES.finditer(text) if each.start() > len(text) / 2]
    return text[: headings[0]] if headings else text
