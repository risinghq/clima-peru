"""Where the text of a study comes from, and when a study is read again."""

from pathlib import Path

import httpx2
import msgspec
import pytest

from clima_peru.paper import Paper
from clima_peru.reading import library
from clima_peru.reading.finding import Reading, Source
from clima_peru.reading.interpret import Interpretation
from clima_peru.reading.texts import MAX_BYTES, fetch_text

from .conftest import GLACIER


TITLE = "Retroceso glaciar en la cordillera"
BODY = f"{TITLE}\n" + "El hielo perdió la mitad de su área. " * 300

HANDLE = "https://repositorio.edu.pe/handle/1/2"
ITEM = "https://repositorio.edu.pe/items/ce33260e-6000-414e-ac0d-03c3d900451c"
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
    if address == ITEM:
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


def test_a_repository_gives_its_own_text_when_the_pdf_is_too_large() -> None:
    with httpx2.Client(transport=httpx2.MockTransport(repository)) as client:
        assert fetch_text(client, TITLE, [HANDLE]) == BODY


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
    paper = msgspec.convert(msgspec.to_builtins(GLACIER.study) | {"abstract": abstract}, Paper)
    (tmp_path / f"{paper.id}.txt").write_text(full_text)
    readings = tmp_path / "readings"
    readings.mkdir()
    if read_from:
        library.write_reading(readings, msgspec.structs.replace(GLACIER, source=read_from))

    asked: list[Source] = []

    def interpret(_paper: Paper, text: str, source: Source) -> Interpretation:
        # The abstract holds the main results, so it is read along with the full text.
        assert abstract in text
        assert full_text in text
        asked.append(source)
        reading: Reading = msgspec.structs.replace(GLACIER, source=source)
        return Interpretation(reading, [])

    monkeypatch.setattr(library, "interpret", interpret)
    library.read_papers([paper], tmp_path, readings)

    assert asked == expected
