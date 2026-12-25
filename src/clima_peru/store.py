"""Writes and reads the one SQLite file that the API serves.

The file is a build product: `clima build` makes it again from `readings/` and
`answers/`, so it has no migrations. The API opens it read-only.
"""

import sqlite3

from collections.abc import Sequence
from pathlib import Path

import msgspec
import numpy as np

from clima_peru.answering.answer import Answer
from clima_peru.embedder import Vectors
from clima_peru.finding_record import FindingRecord, records_of
from clima_peru.reading.finding import Reading


SCHEMA = """
CREATE TABLE readings (study_id TEXT PRIMARY KEY, body TEXT NOT NULL) STRICT;
CREATE TABLE answers (slug TEXT PRIMARY KEY, body TEXT NOT NULL) STRICT;
CREATE TABLE vectors (finding_id TEXT PRIMARY KEY, vector BLOB NOT NULL) STRICT;
CREATE VIRTUAL TABLE words USING fts5(
    finding_id UNINDEXED, message, explanation, labels, study,
    tokenize = "unicode61 remove_diacritics 2"
);
"""


def write_store(
    path: Path,
    readings: Sequence[Reading],
    answers: Sequence[Answer],
    vectors: Sequence[bytes],
) -> None:
    """Replace the file whole, so a reader never sees half of it.

    The vectors are those of every finding, in the order `records_of` gives them.
    """
    draft = path.with_suffix(".tmp")
    draft.unlink(missing_ok=True)

    connection = sqlite3.connect(draft)
    try:
        with connection:
            connection.executescript(SCHEMA)
            _write_rows(connection, readings, answers, vectors)
    finally:
        connection.close()

    draft.replace(path)


def _write_rows(
    connection: sqlite3.Connection,
    readings: Sequence[Reading],
    answers: Sequence[Answer],
    vectors: Sequence[bytes],
) -> None:
    connection.executemany(
        "INSERT INTO readings VALUES (?, ?)",
        ((each.study.id, msgspec.json.encode(each).decode()) for each in readings),
    )
    connection.executemany(
        "INSERT INTO answers VALUES (?, ?)",
        ((each.slug, msgspec.json.encode(each).decode()) for each in answers),
    )

    records = [record for reading in readings for record in records_of(reading)]
    connection.executemany(
        "INSERT INTO vectors VALUES (?, ?)",
        zip((record.id for record in records), vectors, strict=True),
    )
    connection.executemany(
        "INSERT INTO words VALUES (?, ?, ?, ?, ?)",
        (_words_of(record, reading) for reading in readings for record in records_of(reading)),
    )


def _words_of(record: FindingRecord, reading: Reading) -> tuple[str, str, str, str, str]:
    finding = record.finding
    labels = [*finding.zones, *finding.regions, *finding.topics, finding.place or ""]
    names = [author.name for author in reading.study.authors]
    return (
        record.id,
        finding.message,
        finding.explanation,
        " ".join(labels),
        " ".join([reading.study.title, *names]),
    )


class Store:
    def __init__(self, path: Path) -> None:
        # The connection only reads, so threads can share it.
        self._connection = sqlite3.connect(
            f"{path.resolve().as_uri()}?mode=ro", uri=True, check_same_thread=False
        )

    def close(self) -> None:
        self._connection.close()

    def readings(self) -> list[Reading]:
        rows = self._connection.execute("SELECT body FROM readings ORDER BY rowid")
        return [msgspec.json.decode(body, type=Reading) for (body,) in rows]

    def answers(self) -> list[Answer]:
        rows = self._connection.execute("SELECT body FROM answers ORDER BY rowid")
        return [msgspec.json.decode(body, type=Answer) for (body,) in rows]

    def vectors(self) -> tuple[list[str], Vectors]:
        """The id of every finding, and their vectors as rows in the same order."""
        rows = self._connection.execute("SELECT finding_id, vector FROM vectors").fetchall()
        vectors = np.frombuffer(b"".join(vector for _, vector in rows), dtype=np.float32)
        return [finding_id for finding_id, _ in rows], vectors.reshape(len(rows), -1)

    def findings_with(self, word: str) -> set[str]:
        """Findings that hold the word, in singular or plural."""
        forms = {word, f"{word}s", f"{word}es", word.removesuffix("s"), word.removesuffix("es")}
        query = " OR ".join(f'"{form}"' for form in sorted(forms) if form)
        rows = self._connection.execute(
            "SELECT finding_id FROM words WHERE words MATCH ?", (query,)
        )
        return {finding_id for (finding_id,) in rows}
