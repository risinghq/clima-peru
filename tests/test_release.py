"""A release leaves one machine and arrives whole at another, which proves it there."""

import hashlib
import subprocess
import sys

from collections.abc import Sequence
from functools import partial
from pathlib import Path

import httpx2
import msgspec
import pytest

from clima_peru import cli, places
from clima_peru.corrections import Correction, corrected
from clima_peru.finding_record import records_of
from clima_peru.published import Collection
from clima_peru.reading.files import fingerprint, load_readings, write_reading
from clima_peru.release import pack, publish

from .conftest import DENGUE, GLACIER, glacier_paper


TEXT = " ".join(
    each.quote
    for each in (*GLACIER.findings, GLACIER.method, *GLACIER.recommendations)
    if each is not None
)
ABSTRACT = "Se estudió el clima del Perú."


class Hub:
    """Holds what the command of Hugging Face uploads, and serves it."""

    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}

    def run(self, command: Sequence[str], **_options: object) -> None:
        if "upload" in command:
            self.files = {each.name: each.read_bytes() for each in places.RELEASE.iterdir()}

    def serve(self, request: httpx2.Request) -> httpx2.Response:
        *_, version, name = request.url.path.split("/")
        assert version == "2027.01.01"
        return httpx2.Response(200, content=self.files[name])


@pytest.fixture
def hub(monkeypatch: pytest.MonkeyPatch) -> Hub:
    hub = Hub()
    monkeypatch.setattr(subprocess, "run", hub.run)
    served = partial(httpx2.Client, transport=httpx2.MockTransport(hub.serve))
    monkeypatch.setattr(httpx2, "Client", served)
    return hub


@pytest.fixture
def elsewhere(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, hub: Hub) -> Path:
    """Another checkout, with the pin of a release of two studies and none of its data."""
    first, second = tmp_path / "first", tmp_path / "second"
    for folder in (places.READINGS, places.ANSWERS, places.EVALUATION, places.TEXTS):
        (first / folder).mkdir(parents=True)
    second.mkdir()
    monkeypatch.chdir(first)

    read = msgspec.structs.replace(GLACIER, text=fingerprint(f"{ABSTRACT}\n\n{TEXT}"))
    write_reading(places.READINGS, read)
    write_reading(places.READINGS, DENGUE)
    places.VECTORS.write_text("a vector\n")
    for study in ("W1", "W2"):
        (places.TEXTS / f"{study}.txt").write_text(TEXT)

    free = glacier_paper(ABSTRACT)
    closed = msgspec.structs.replace(free, id="W2", licences=["cc-by", "cc-by-nc"])
    publish(pack([free, closed], Collection([read, DENGUE], []), "2027.01.01"))
    assert "W2.txt" not in hub.files

    for kept in (places.PIN, places.CORRECTIONS):
        (second / kept).write_text(kept.read_text() if kept.exists() else "[]")
    monkeypatch.chdir(second)
    return second


def run(monkeypatch: pytest.MonkeyPatch, *arguments: str) -> None:
    monkeypatch.setattr(sys, "argv", ["clima", *arguments])
    cli.main()


@pytest.mark.usefixtures("elsewhere")
def test_a_release_can_be_proven_where_nothing_else_is(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    run(monkeypatch, "pull", "--evidence")
    assert {each.study.id for each in load_readings(places.READINGS)} == {"W1", "W2"}
    assert places.VECTORS.read_text() == "a vector\n"
    # The text of the study under a closer licence stays where it was read, and so does its abstract.
    assert [each.name for each in places.TEXTS.iterdir()] == ["W1.txt"]

    run(monkeypatch, "prove")
    said = capsys.readouterr().out
    assert "3 of 3 claims hold in 1 studies" in said
    assert "0 texts are not the ones that were read" in said


@pytest.mark.usefixtures("elsewhere")
def test_a_pull_never_loses_work_unless_told_to(monkeypatch: pytest.MonkeyPatch) -> None:
    places.READINGS.mkdir(parents=True)
    write_reading(places.READINGS, msgspec.structs.replace(GLACIER, limits="Una lectura nueva."))

    with pytest.raises(SystemExit, match="would replace data/readings"):
        run(monkeypatch, "pull")
    assert load_readings(places.READINGS)[0].limits == "Una lectura nueva."

    run(monkeypatch, "pull", "--replace")
    assert load_readings(places.READINGS)[0].limits == GLACIER.limits


@pytest.mark.usefixtures("elsewhere")
def test_a_new_pin_replaces_data_that_nobody_changed(
    hub: Hub, monkeypatch: pytest.MonkeyPatch
) -> None:
    run(monkeypatch, "pull")
    hub.files["vectors.txt"] = b"another vector\n"
    pin = msgspec.json.decode(places.PIN.read_bytes())
    pin["files"]["vectors.txt"] = hashlib.sha256(hub.files["vectors.txt"]).hexdigest()
    places.PIN.write_bytes(msgspec.json.encode(pin))

    run(monkeypatch, "pull")

    assert places.VECTORS.read_text() == "another vector\n"


@pytest.mark.usefixtures("elsewhere")
def test_a_file_that_is_not_the_pinned_one_is_refused(
    hub: Hub, monkeypatch: pytest.MonkeyPatch
) -> None:
    hub.files["readings.tar.gz"] += b"more"

    with pytest.raises(SystemExit, match="is not the file that was pinned"):
        run(monkeypatch, "pull")
    assert not places.READINGS.exists()


def test_a_correction_changes_what_is_published_and_not_the_reading() -> None:
    (glacier,), (dengue,) = records_of(GLACIER), records_of(DENGUE)
    corrections = [
        {"finding": glacier.id, "reason": "más claro", "message": "Quedó la mitad del hielo."},
        {"finding": dengue.id, "reason": "no es un resultado", "drop": True},
    ]
    found = msgspec.convert(corrections, list[Correction])

    first, second = corrected([GLACIER, DENGUE], {each.finding: each for each in found})

    assert first.findings[0].message == "Quedó la mitad del hielo."
    assert first.findings[0].explanation == GLACIER.findings[0].explanation
    assert second.findings == []
