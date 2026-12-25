"""Writes and reads the one SQLite file that holds the corpus.

The file is a build product: `clima build` makes it again from the candidates,
so it has no migrations. The API opens it read-only.
"""

import sqlite3

from collections.abc import Sequence
from pathlib import Path

import msgspec
import numpy as np

from clima_peru.embedder import Vectors
from clima_peru.paper import Paper


SCHEMA = """
CREATE TABLE papers (id TEXT PRIMARY KEY, body TEXT NOT NULL, vector BLOB NOT NULL) STRICT;
CREATE VIRTUAL TABLE words USING fts5(
    paper_id UNINDEXED, title, abstract, authors, tokenize = "unicode61 remove_diacritics 2"
);
"""


def write_store(path: Path, papers: Sequence[Paper], vectors: Sequence[bytes]) -> None:
    """Replace the file whole, so a reader never sees half a corpus."""
    draft = path.with_suffix(".tmp")
    draft.unlink(missing_ok=True)

    connection = sqlite3.connect(draft)
    try:
        with connection:
            connection.executescript(SCHEMA)
            connection.executemany(
                "INSERT INTO papers VALUES (?, ?, ?)",
                (
                    (paper.id, msgspec.json.encode(paper).decode(), vector)
                    for paper, vector in zip(papers, vectors, strict=True)
                ),
            )
            connection.executemany(
                "INSERT INTO words VALUES (?, ?, ?, ?)",
                ((paper.id, paper.title, paper.abstract, _author_names(paper)) for paper in papers),
            )
    finally:
        connection.close()

    draft.replace(path)


class Store:
    def __init__(self, path: Path) -> None:
        # The connection only reads, so threads can share it.
        self._connection = sqlite3.connect(
            f"{path.resolve().as_uri()}?mode=ro", uri=True, check_same_thread=False
        )

    def close(self) -> None:
        self._connection.close()

    def papers(self) -> tuple[list[Paper], Vectors]:
        """Every paper, and their vectors as rows in the same order."""
        rows = self._connection.execute("SELECT body, vector FROM papers").fetchall()
        papers = [msgspec.json.decode(body, type=Paper) for body, _ in rows]
        vectors = np.frombuffer(b"".join(vector for _, vector in rows), dtype=np.float32)
        return papers, vectors.reshape(len(rows), -1)

    def papers_with(self, word: str) -> set[str]:
        """Papers that hold the word, in singular or plural."""
        forms = {word, f"{word}s", f"{word}es", word.removesuffix("s"), word.removesuffix("es")}
        rows = self._connection.execute(
            "SELECT paper_id FROM words WHERE words MATCH ?",
            (" OR ".join(f'"{form}"' for form in sorted(forms) if form),),
        )
        return {paper_id for (paper_id,) in rows}


def _author_names(paper: Paper) -> str:
    return ", ".join(author.name for author in paper.authors)
