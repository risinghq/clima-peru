"""Where the text of a study comes from, and when a study is read again."""

from collections.abc import Sequence
from io import BytesIO
from pathlib import Path
from typing import Any

import httpx2
import msgspec
import pypdfium2  # pyright: ignore[reportMissingTypeStubs]
import pytest

from clima_peru.paper import Paper
from clima_peru.reading import downloads, library
from clima_peru.reading.check import Correction
from clima_peru.reading.describe import Description
from clima_peru.reading.files import load_readings, write_reading
from clima_peru.reading.finding import CheckedFinding, Finding, Reading, Source
from clima_peru.reading.judge import Verdict
from clima_peru.reading.scans import can_read_scans
from clima_peru.reading.texts import MAX_BYTES, fetch_text, read_pdf

from .conftest import GLACIER, POTATO, glacier_paper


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

    def no_copies(_ids: Sequence[str]) -> dict[str, list[str]]:
        return {}

    def client() -> httpx2.Client:
        return httpx2.Client(transport=httpx2.MockTransport(serve))

    monkeypatch.setattr(downloads, "fetch_open_copies", no_copies)
    monkeypatch.setattr(downloads, "open_client", client)

    downloads.download_texts([paper], tmp_path, again=False)
    assert "403" in (tmp_path / f"{paper.id}.failed").read_text()
    tried = len(asked)

    downloads.download_texts([paper], tmp_path, again=False)
    assert len(asked) == tried

    downloads.download_texts([paper], tmp_path, again=True)
    assert len(asked) > tried


@pytest.mark.parametrize(
    ("read_from", "full_text", "expected"),
    [
        (None, "", ["abstract"]),
        ("abstract", "", []),
        ("abstract", BODY, ["full"]),
        ("full", BODY, []),
        ("full", "", []),
    ],
)
def test_a_study_is_read_once_from_the_best_text_there_is(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    read_from: Source | None,
    full_text: str,
    expected: list[Source],
) -> None:
    abstract = "El hielo se redujo. " * 40
    paper = glacier_paper(abstract)
    (tmp_path / f"{paper.id}.txt").write_text(full_text)
    readings = tmp_path / "readings"
    readings.mkdir()
    if read_from:
        write_reading(readings, msgspec.structs.replace(GLACIER, source=read_from))

    asked: list[Source] = []

    def interpret(_paper: Paper, text: str, source: Source) -> Reading:
        # The abstract holds the main results, so it is read along with the full text.
        assert abstract in text
        assert full_text in text
        asked.append(source)
        return msgspec.structs.replace(GLACIER, source=source)

    monkeypatch.setattr(library, "interpret", interpret)
    library.read_papers([paper], tmp_path, readings)

    assert asked == expected


def test_a_second_reading_without_findings_keeps_what_the_new_text_still_proves(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    good = GLACIER.findings[0]
    gone = msgspec.structs.replace(good, quote="Esta oración ya no está en el texto del estudio.")
    paper = glacier_paper()
    (tmp_path / f"{paper.id}.txt").write_text(f"{BODY} {good.quote}")
    readings = tmp_path / "readings"
    readings.mkdir()
    earlier = msgspec.structs.replace(GLACIER, source="abstract", findings=[good, gone])
    write_reading(readings, earlier)

    def interpret(_paper: Paper, _text: str, source: Source) -> Reading:
        return msgspec.structs.replace(
            GLACIER, source=source, findings=[], reader="another", text="new"
        )

    monkeypatch.setattr(library, "interpret", interpret)
    library.read_papers([paper], tmp_path, readings)

    (kept,) = load_readings(readings)
    assert (kept.source, kept.text) == ("full", "new")
    assert kept.findings == [good]
    # The one who found it is named, not the one who found nothing.
    assert kept.reader == GLACIER.reader
    assert any("not in the paper" in each.outcome for each in kept.changes)


def test_judging_again_keeps_what_passes_and_its_quote(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    good = GLACIER.findings[0]
    borrowed = msgspec.structs.replace(good, quote="Otros autores hallaron 48% entre 2000 y 2020.")
    readings = tmp_path / "readings"
    readings.mkdir()
    write_reading(readings, msgspec.structs.replace(GLACIER, findings=[good, borrowed]))
    paper = glacier_paper()
    (tmp_path / f"{paper.id}.txt").write_text(f"{good.quote} {borrowed.quote}")

    asked: list[int] = []

    def judge(_paper: Paper, _text: str, findings: Sequence[Finding]) -> list[Verdict]:
        asked.append(len(findings))
        return [
            Verdict(
                decision="publicar" if each.quote == good.quote else "descartar",
                reason="",
                message=each.message,
                explanation=each.explanation,
                interest=3,
            )
            for each in findings
        ]

    monkeypatch.setattr("clima_peru.reading.interpret.judge", judge)
    # The second run finds the reading judged and leaves it alone.
    for _ in range(2):
        library.judge_readings([paper], tmp_path, readings, before="2026-12-26")

    (judged,) = load_readings(readings)
    assert judged.findings == [msgspec.structs.replace(good, interest=3)]
    assert asked == [2]


def test_checking_corrects_an_explanation_once_and_adds_no_unproven_number(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = GLACIER.findings[0]
    second = msgspec.structs.replace(first, message=f"{first.message} Otra vez.")
    readings = tmp_path / "readings"
    readings.mkdir()
    write_reading(readings, msgspec.structs.replace(GLACIER, findings=[first, second]))
    paper = glacier_paper()
    (tmp_path / f"{paper.id}.txt").write_text(first.quote)

    supported = "Compararon imágenes de satélite tomadas en distintos años."
    corrections = {
        first.message: supported,
        second.message: "Compararon 7777 imágenes de satélite.",
    }
    asked: list[str] = []

    def check(_paper: Paper, _text: str, finding: CheckedFinding) -> Correction:
        asked.append(finding.message)
        return Correction(
            errors=["El estudio no lo dice."], explanation=corrections[finding.message]
        )

    monkeypatch.setattr("clima_peru.reading.interpret.check", check)
    # The second run finds the reading checked and leaves it alone.
    for _ in range(2):
        library.check_readings([paper], tmp_path, readings)

    (checked,) = load_readings(readings)
    assert checked.findings == [msgspec.structs.replace(first, explanation=supported), second]
    assert asked == [first.message, second.message]


def test_describing_asks_again_for_a_miscopied_method_and_drops_unproven_advice(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert GLACIER.method
    bare = msgspec.structs.replace(GLACIER, method=None, recommendations=[], describer=None)
    readings = tmp_path / "readings"
    readings.mkdir()
    write_reading(readings, bare)
    paper = glacier_paper()
    advice = GLACIER.recommendations[0]
    (tmp_path / f"{paper.id}.txt").write_text(f"{GLACIER.method.quote}\n{advice.quote}")

    miscopied = msgspec.structs.replace(GLACIER.method, quote=f"{GLACIER.method.quote} x")
    invented = msgspec.structs.replace(advice, text="Medir el hielo de 7777 glaciares.")
    answers = [
        Description(miscopied, [advice, invented]),
        Description(GLACIER.method, []),
    ]

    def describe(*_: object) -> Description:
        return answers.pop(0)

    monkeypatch.setattr("clima_peru.reading.interpret.describe", describe)
    # The second run finds the reading described and leaves it alone.
    for _ in range(2):
        library.describe_readings([paper], tmp_path, readings)

    (described,) = load_readings(readings)
    assert described.method == GLACIER.method
    assert described.recommendations == [advice]
    assert answers == []


def test_a_label_two_answers_agree_on_reaches_its_study_and_one_out_of_order_marks_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plain = msgspec.structs.replace(POTATO.findings[0], responses=[])
    for each in (GLACIER, msgspec.structs.replace(POTATO, findings=[plain, plain])):
        write_reading(tmp_path, each)

    first: list[dict[str, object]] = [
        {"number": 1, "responses": []},
        {"number": 2, "responses": ["adaptacion"]},
        {"number": 3, "responses": ["adaptacion", "mitigacion"]},
    ]
    on_the_marked: list[dict[str, object]] = [
        {"number": 1, "responses": []},
        {"number": 2, "responses": ["mitigacion"]},
    ]
    answers = [first[::-1], first, on_the_marked]

    def ask(*asked: Any) -> object:
        return msgspec.convert({"labels": answers.pop(0)}, asked[-1])

    monkeypatch.setattr("clima_peru.reading.codex.ask", ask)

    library.label_readings(tmp_path)
    assert [each.labeller for each in load_readings(tmp_path)] == [None, None]

    # The last run finds every reading labelled and asks nothing.
    for _ in range(2):
        library.label_readings(tmp_path)
    responses = [
        [each.responses for each in reading.findings] for reading in load_readings(tmp_path)
    ]
    assert responses == [[[]], [[], ["mitigacion"]]]
