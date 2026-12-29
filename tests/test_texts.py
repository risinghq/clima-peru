"""Where the text of a study comes from."""

from collections.abc import Sequence
from io import BytesIO
from pathlib import Path
from typing import Any

import httpx2
import msgspec
import pypdfium2  # pyright: ignore[reportMissingTypeStubs]
import pytest

from clima_peru.reading import downloads
from clima_peru.reading.scans import can_read_scans
from clima_peru.reading.texts import MAX_BYTES, fetch_text, read_pdf

from .conftest import glacier_paper


# PDFium comes without types.
pdfium: Any = pypdfium2

TITLE = "Retroceso glaciar en la cordillera"
BODY = f"{TITLE}\n" + "El hielo perdió la mitad de su área. " * 300

HANDLE = "https://repositorio.edu.pe/handle/1/2"
ITEM = "https://repositorio.edu.pe/items/ce33260e-6000-414e-ac0d-03c3d900451c"
EMPTY_HANDLE = "https://repositorio.edu.pe/handle/1/3"
FOUND = "https://repositorio.edu.pe/server/api/pid/find?id=1/3"
DESCRIBED = ITEM.replace("/items/", "/server/api/core/items/")
FILES = "https://repositorio.edu.pe/server/api/core/bitstreams"


def bundle(name: str, file: str, size: int) -> dict[str, object]:
    link = {"content": {"href": f"{FILES}/{file}/content"}}
    files = {"bitstreams": [{"name": file, "sizeBytes": size, "_links": link}]}
    return {"name": name, "_embedded": {"bitstreams": {"_embedded": files}}}


def repository(request: httpx2.Request) -> httpx2.Response:
    """A DSpace site whose PDF is too large and whose page names no PDF."""
    address = str(request.url)
    if address == HANDLE:
        return httpx2.Response(302, headers={"location": ITEM})
    if address == FOUND:
        return httpx2.Response(302, headers={"location": DESCRIBED})
    if address == EMPTY_HANDLE:
        return httpx2.Response(200, text="<html><ds-app></ds-app></html>")
    if address in {ITEM, DESCRIBED}:
        return httpx2.Response(200, text="<html></html>")
    if address.endswith("/bundles?embed=bitstreams"):
        bundles = [
            bundle("ORIGINAL", "tesis.pdf", MAX_BYTES + 1),
            bundle("TEXT", "tesis.pdf.txt", 9_000),
        ]
        return httpx2.Response(200, json={"_embedded": {"bundles": bundles}})
    if address == f"{FILES}/tesis.pdf.txt/content":
        return httpx2.Response(200, text=BODY)
    return httpx2.Response(404)


def typed_page(lines: Sequence[str]) -> bytes:
    """A PDF with one page of text. It has no table of offsets, which PDFium rebuilds."""
    shown = " ".join(f"({line}) Tj T*" for line in lines)
    content = f"BT /F 12 Tf 16 TL 50 740 Td {shown} ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R"
        " /Resources << /Font << /F 5 0 R >> >> >>",
        f"<< /Length {len(content)} >>\nstream\n{content}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    body = "".join(f"{number} 0 obj\n{each}\nendobj\n" for number, each in enumerate(objects, 1))
    return f"%PDF-1.4\n{body}trailer << /Root 1 0 R >>\n%%EOF".encode("ascii")


def scan(lines: Sequence[str]) -> bytes:
    """A PDF that holds only the image of a typed page."""
    typed = pdfium.PdfDocument(typed_page(lines))
    width, height = typed[0].get_size()

    scanned = pdfium.PdfDocument.new()
    page = scanned.new_page(width, height)
    image = pdfium.PdfImage.new(scanned)
    image.set_bitmap(typed[0].render(scale=200 / 72))
    image.set_matrix(pdfium.PdfMatrix().scale(width, height))
    page.insert_obj(image)
    page.gen_content()

    pdf = BytesIO()
    scanned.save(pdf)
    return pdf.getvalue()


@pytest.mark.skipif(not can_read_scans(), reason="needs Tesseract")
def test_a_scanned_report_is_read_from_its_page_images() -> None:
    pdf = scan([TITLE, *["El hielo de la cordillera se redujo a la mitad en 1987."] * 30])

    text = read_pdf(pdf, TITLE)

    assert text is not None
    assert text.count("se redujo a la mitad en 1987") >= 25
    assert read_pdf(pdf, "Calidad del aire urbano") is None


@pytest.mark.parametrize("page", [HANDLE, EMPTY_HANDLE])
def test_a_repository_gives_its_own_text_when_the_pdf_is_too_large(page: str) -> None:
    with httpx2.Client(transport=httpx2.MockTransport(repository)) as client:
        text, _ = fetch_text(client, TITLE, [page])

    assert text == BODY


def test_a_failed_download_says_why_and_is_tried_again_only_when_asked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paper = msgspec.structs.replace(glacier_paper(), copies=["https://repositorio.edu.pe/x"])
    asked: list[str] = []

    def serve(request: httpx2.Request) -> httpx2.Response:
        asked.append(str(request.url))
        return httpx2.Response(403)

    def client() -> httpx2.Client:
        return httpx2.Client(transport=httpx2.MockTransport(serve))

    monkeypatch.setattr(downloads, "open_client", client)

    downloads.download_texts([paper], tmp_path, again=False)
    assert "403" in (tmp_path / f"{paper.id}.failed").read_text()
    tried = len(asked)

    downloads.download_texts([paper], tmp_path, again=False)
    assert len(asked) == tried

    downloads.download_texts([paper], tmp_path, again=True)
    assert len(asked) > tried
