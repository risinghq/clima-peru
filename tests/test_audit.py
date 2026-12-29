"""Whether the published readings can be proven again, and how often they are right."""

import gzip
import sys

from pathlib import Path

import msgspec
import pytest

from clima_peru import cli
from clima_peru.finding_record import records_of
from clima_peru.reading.evaluation import (
    FindingLabel,
    Labels,
    SilentLabel,
    changed_since_judged,
    evaluate,
    words_of,
)
from clima_peru.reading.files import load_readings, write_reading
from clima_peru.reading.finding import Reading

from .conftest import DENGUE, GLACIER, POTATO


PROVEN = " ".join(
    each.quote
    for each in (*GLACIER.findings, GLACIER.method, *GLACIER.recommendations)
    if each is not None
)
# What OpenAlex says of that study.
CATALOGUED: dict[str, object] = {
    "id": f"https://openalex.org/{GLACIER.study.id}",
    "doi": None,
    "display_name": GLACIER.study.title,
    "publication_year": GLACIER.study.year,
    "language": "es",
    "type": "article",
    "is_retracted": False,
    "cited_by_count": GLACIER.study.citations,
    "abstract_inverted_index": {"Glaciares": [0], "del": [1], "Perú": [2]},
    "authorships": [],
    "primary_location": None,
    "open_access": {"is_oa": True, "oa_url": GLACIER.study.open_url},
}


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A checkout with one study that was read and its text."""
    (tmp_path / "data/texts").mkdir(parents=True)
    (tmp_path / "readings").mkdir()
    for catalogue, records in (("candidates", [CATALOGUED]), ("repositories", [])):
        packed = gzip.compress(msgspec.json.encode(records))
        (tmp_path / f"data/{catalogue}.json.gz").write_bytes(packed)
    write_reading(tmp_path / "readings", GLACIER)

    monkeypatch.chdir(tmp_path)
    return tmp_path


def run(monkeypatch: pytest.MonkeyPatch, *arguments: str) -> None:
    monkeypatch.setattr(sys, "argv", ["clima", *arguments])
    cli.main()


def test_proving_records_the_text_and_says_when_it_changes(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    text = project / f"data/texts/{GLACIER.study.id}.txt"
    text.write_text(PROVEN)

    run(monkeypatch, "prove", "--record")
    (recorded,) = load_readings(project / "readings")
    assert recorded.text
    assert msgspec.structs.replace(recorded, text=GLACIER.text) == GLACIER

    text.write_text(f"{PROVEN} Una línea nueva.")
    capsys.readouterr()
    run(monkeypatch, "prove")
    assert f"1 texts changed since they were recorded {GLACIER.study.id}" in capsys.readouterr().out


def test_proving_fails_and_records_nothing_when_a_quote_is_not_in_the_text(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    without_the_finding = PROVEN.replace(GLACIER.findings[0].quote, "")
    (project / f"data/texts/{GLACIER.study.id}.txt").write_text(without_the_finding)

    with pytest.raises(SystemExit, match="1 failed"):
        run(monkeypatch, "prove", "--record")

    assert load_readings(project / "readings") == [GLACIER]


def label(reading: Reading, *faults: str) -> FindingLabel:
    (record,) = records_of(reading)
    judged = {"id": record.id, "words": words_of(reading.findings[0]), "faults": faults}
    return msgspec.convert(judged, FindingLabel)


def test_a_rate_weighs_each_group_by_its_size_and_a_correction_does_not_raise_it(
    tmp_path: Path,
) -> None:
    silent = msgspec.structs.replace(
        GLACIER, study=msgspec.structs.replace(GLACIER.study, id="W4"), findings=[]
    )
    readings = tmp_path / "readings"
    readings.mkdir()
    for each in (GLACIER, DENGUE, POTATO, silent):
        write_reading(readings, each)

    # The only finding from a full text is wrong. One of the two from abstracts was judged right.
    labels = Labels(
        labeller="someone",
        date="2026-12-29",
        findings=[label(GLACIER, "figure"), label(DENGUE)],
        silent=[SilentLabel("W4", missed=True)],
    )
    (tmp_path / "labels.json").write_bytes(msgspec.json.encode(labels))

    rates = dict(evaluate(readings, tmp_path))
    right = rates["findings with no fault"]
    assert right.share == pytest.approx(2 / 3)
    assert right.low < right.share < right.high
    assert rates["studies without findings that had one"].share == 1
    assert changed_since_judged(readings, tmp_path) == 0

    corrected = msgspec.structs.replace(GLACIER.findings[0], figure=None)
    write_reading(readings, msgspec.structs.replace(GLACIER, findings=[corrected]))
    assert dict(evaluate(readings, tmp_path)) == rates
    assert changed_since_judged(readings, tmp_path) == 1
