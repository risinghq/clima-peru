"""Writes everything the Worker reads as files, so it serves them without a database.

`web/worker/data.ts` reads these files and holds the same names. What a search needs is packed
in bytes, because a new instance of the Worker would spend a visitor's time parsing JSON.
"""

import re
import shutil

from collections import defaultdict
from collections.abc import Sequence
from itertools import accumulate
from pathlib import Path

import msgspec
import numpy as np

from clima_peru.export import bibtex_entry, csv_header, csv_row, ris_entry
from clima_peru.finding_record import FindingRecord
from clima_peru.labels import without_accents
from clima_peru.published import Collection
from clima_peru.reading.finding import Reading
from clima_peru.vectors import Vectors


WORD = re.compile(r"\w+")
# A download of a few findings then reads a small part of the whole export.
ENTRIES_PER_PART = 250
# The Worker tests the values of a facet with the bits of one number.
MOST_VALUES = 32


def write_site_data(folder: Path, collection: Collection, vectors: Vectors) -> None:
    """Replace the folder. The vectors are those of the findings, in the collection's order."""
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)

    _write_pages(folder, collection, vectors)
    _write_search(folder, collection, vectors)
    _write_exports(folder / "export", collection)


def _write_pages(folder: Path, collection: Collection, vectors: Vectors) -> None:
    """One file for each answer that is the same for everyone."""
    _write_json(folder / "overview.json", collection.overview())
    _write_json(folder / "evidence.json", collection.evidence())
    for answer in collection.answers:
        _write_json(folder / "questions" / f"{answer.slug}.json", collection.answer(answer))

    related = collection.related(vectors)
    for study_id, reading in collection.readings.items():
        detail = collection.study(reading, related.get(study_id, []))
        _write_json(folder / "studies" / f"{study_id}.json", detail)


def _write_search(folder: Path, collection: Collection, vectors: Vectors) -> None:
    """What a search reads. A finding is its place in every file, and so is a study."""
    readings = list(collection.readings.values())
    _write_json(folder / "findings.json", _columns(collection, readings))
    names = [[_plain(author.name) for author in each.study.authors] for each in readings]
    _write_json(folder / "authors.json", names)

    rows_by_word = _rows_by_word(collection)
    (folder / "words.txt").write_text("\n".join(rows_by_word), encoding="utf-8")
    _write_pack(
        folder / "rows.bin", [np.array(rows, "<u2").tobytes() for rows in rows_by_word.values()]
    )
    (folder / "vectors.bin").write_bytes(vectors.tobytes())
    cards = [msgspec.json.encode(collection.card(each)) for each in collection.findings]
    _write_pack(folder / "cards.bin", cards)


def _columns(collection: Collection, readings: Sequence[Reading]) -> dict[str, object]:
    """What a search filters and orders by."""
    records = collection.findings
    findings = [each.finding for each in records]
    places = {each.study.id: place for place, each in enumerate(readings)}

    return {
        "studies": {
            "ids": [each.study.id for each in readings],
            "years": [each.study.year for each in readings],
        },
        "findings": {
            "studies": [places[each.study_id] for each in records],
            "interest": [each.interest for each in findings],
            "facets": {
                "zones": _facet([each.zones for each in findings]),
                "topics": _facet([each.topics for each in findings]),
                "regions": _facet([each.regions for each in findings]),
                "kinds": _facet([[each.kind] for each in findings]),
                "responses": _facet([each.responses for each in findings]),
                "publications": _facet([[each.publication] for each in records]),
            },
        },
        "export": {"entries_per_part": ENTRIES_PER_PART, "csv_header": csv_header()},
    }


def _facet(rows: Sequence[Sequence[str]]) -> dict[str, object]:
    """The values of a facet, and for each finding a number whose bits say which it has."""
    values = sorted({value for row in rows for value in row})
    if len(values) > MOST_VALUES:
        message = f"A facet takes at most {MOST_VALUES} values, and this has {len(values)}."
        raise ValueError(message)

    bit_of = {value: 1 << place for place, value in enumerate(values)}
    return {"values": values, "rows": [sum(bit_of[value] for value in set(row)) for row in rows]}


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
    return without_accents(text.lower())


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


def _write_pack(file: Path, entries: Sequence[bytes]) -> None:
    """The entries in one file: how many there are, where each one starts and ends, and they."""
    ends = accumulate((len(each) for each in entries), initial=0)
    header = np.array([len(entries), *ends], "<u4").tobytes()
    file.write_bytes(b"".join([header, *entries]))


def _write_json(file: Path, content: object) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(msgspec.json.encode(content))
