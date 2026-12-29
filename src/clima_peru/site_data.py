"""Writes everything the Worker reads as files, so it serves them without a database.

`web/worker/data.ts` reads these files and holds the same names.
"""

import re
import shutil

from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path
from unicodedata import combining, normalize

import msgspec

from clima_peru.export import bibtex_entry, csv_header, csv_row, ris_entry
from clima_peru.finding_record import FindingRecord, records_of
from clima_peru.published import Collection
from clima_peru.reading.finding import Reading
from clima_peru.vectors import MODEL, SCALE, Vectors


WORD = re.compile(r"\w+")
# A download of a few findings then reads a small part of the whole export.
ENTRIES_PER_PART = 250


def write_site_data(
    folder: Path, collection: Collection, vectors: Vectors, model: str = MODEL
) -> None:
    """Replace the folder. The vectors are those of the findings, in the collection's order."""
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)

    _write_json(folder / "overview.json", collection.overview())
    _write_json(folder / "evidence.json", collection.evidence())
    for answer in collection.answers:
        _write_json(folder / "questions" / f"{answer.slug}.json", collection.answer(answer))
    _write_studies(folder / "studies", collection, vectors)

    _write_json(folder / "findings.json", _columns(collection, vectors, model))
    _write_json(folder / "words.json", _rows_by_word(collection))
    (folder / "vectors.bin").write_bytes(vectors.tobytes())
    _write_exports(folder / "export", collection)


def _write_studies(folder: Path, collection: Collection, vectors: Vectors) -> None:
    """One file for each study: its page, and its findings as a search shows them."""
    related = collection.related(vectors)
    for study_id, reading in collection.readings.items():
        cards = {each.id: collection.card(each) for each in records_of(reading)}
        detail = collection.study(reading, related.get(study_id, []))
        _write_json(folder / f"{study_id}.json", {"detail": detail, "cards": cards})


def _columns(collection: Collection, vectors: Vectors, model: str) -> dict[str, object]:
    """What a search filters and orders by. A finding is its place in every list."""
    records = collection.findings
    findings = [each.finding for each in records]
    readings = list(collection.readings.values())
    places = {each.study.id: place for place, each in enumerate(readings)}

    return {
        "studies": {
            "ids": [each.study.id for each in readings],
            "years": [each.study.year for each in readings],
            "authors": [[_plain(name.name) for name in each.study.authors] for each in readings],
        },
        "findings": {
            "ids": [each.id for each in records],
            "studies": [places[each.study_id] for each in records],
            "interest": [each.interest for each in findings],
            "zones": [each.zones for each in findings],
            "topics": [each.topics for each in findings],
            "regions": [each.regions for each in findings],
            "kinds": [[each.kind] for each in findings],
            "responses": [each.responses for each in findings],
            "publications": [[each.publication] for each in records],
        },
        "vectors": {"model": model, "dimensions": vectors.shape[1], "scale": SCALE},
        "export": {"entries_per_part": ENTRIES_PER_PART, "csv_header": csv_header()},
    }


def _rows_by_word(collection: Collection) -> dict[str, list[int]]:
    """The findings that hold each word, or whose study has it in its title or authors."""
    rows: defaultdict[str, list[int]] = defaultdict(list)
    for row, record in enumerate(collection.findings):
        words = WORD.findall(_plain(_searched_text(record, collection.readings[record.study_id])))
        for word in sorted(set(words)):
            rows[word].append(row)
    return rows


def _searched_text(record: FindingRecord, reading: Reading) -> str:
    finding = record.finding
    labels = [*finding.zones, *finding.regions, *finding.topics]
    names = [author.name for author in reading.study.authors]
    texts = [finding.message, finding.explanation, *labels, finding.place or ""]
    return " ".join([*texts, reading.study.title, *names])


def _plain(text: str) -> str:
    """Lower case and without accents, as the Worker makes the words of a question."""
    return "".join(letter for letter in normalize("NFD", text.lower()) if not combining(letter))


def _write_exports(folder: Path, collection: Collection) -> None:
    readings = collection.readings
    rows = (csv_row(each, readings[each.study_id]) for each in collection.findings)
    studies = [each.study for each in readings.values()]

    _write_parts(folder / "csv", list(rows))
    _write_parts(folder / "bib", [bibtex_entry(each) for each in studies])
    _write_parts(folder / "ris", [ris_entry(each) for each in studies])


def _write_parts(folder: Path, entries: Sequence[str]) -> None:
    for start in range(0, len(entries), ENTRIES_PER_PART):
        part = entries[start : start + ENTRIES_PER_PART]
        _write_json(folder / f"{start // ENTRIES_PER_PART}.json", part)


def _write_json(file: Path, content: object) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(msgspec.json.encode(content))
