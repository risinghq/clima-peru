"""Keeps the text and the reading of each study, one file for each."""

import hashlib

from pathlib import Path

import msgspec

from clima_peru.files import write_whole
from clima_peru.paper import Paper
from clima_peru.reading.finding import Reading, Source


# An abstract shorter than this says what was studied, not what was found.
MIN_ABSTRACT = 500


def best_text(paper: Paper, texts: Path) -> tuple[str, Source]:
    file = _text_file(texts, paper.id)
    text = file.read_text() if file.exists() else ""
    if text:
        # A file may lack the abstract, which is where a study states its main results.
        return f"{paper.abstract}\n\n{text}", "full"

    return (paper.abstract if len(paper.abstract) >= MIN_ABSTRACT else ""), "abstract"


def fingerprint(text: str) -> str:
    """Tells one text from another without publishing either."""
    return hashlib.sha256(text.encode(errors="replace")).hexdigest()[:16]


def was_tried(texts: Path, paper_id: str) -> bool:
    return _text_file(texts, paper_id).exists() or _failure_file(texts, paper_id).exists()


def has_text(texts: Path, paper_id: str) -> bool:
    return _text_file(texts, paper_id).exists()


def keep_text(texts: Path, paper_id: str, text: str) -> None:
    write_whole(_text_file(texts, paper_id), text.encode(errors="replace"))
    _failure_file(texts, paper_id).unlink(missing_ok=True)


def keep_failure(texts: Path, paper_id: str, problem: str) -> None:
    """Say why a study has no text, so it is not tried again on every run."""
    write_whole(_failure_file(texts, paper_id), f"{problem}\n".encode())


def write_reading(readings: Path, reading: Reading) -> None:
    body = msgspec.json.format(msgspec.json.encode(reading), indent=2)
    write_whole(readings / f"{reading.study.id}.json", body + b"\n")


def load_readings(readings: Path) -> list[Reading]:
    files = sorted(readings.glob("*.json"))
    return [msgspec.json.decode(each.read_bytes(), type=Reading) for each in files]


def _text_file(texts: Path, paper_id: str) -> Path:
    return texts / f"{paper_id}.txt"


def _failure_file(texts: Path, paper_id: str) -> Path:
    return texts / f"{paper_id}.failed"
