"""Keeps the vector of each finding, since embedding is the slow step of a build."""

import hashlib
import sqlite3

from collections.abc import Iterable, Sequence
from pathlib import Path

import numpy as np

from clima_peru.embedder import MODEL, Embedder, Vectors


def embed_cached(cache: Path, texts: Sequence[str]) -> list[bytes]:
    """The vector of each text, embedding only the ones no earlier build saw."""
    keys = [_key(text) for text in texts]

    connection = sqlite3.connect(cache)
    try:
        connection.execute("CREATE TABLE IF NOT EXISTS vectors (key TEXT PRIMARY KEY, vector BLOB)")
        known: dict[str, bytes] = dict(connection.execute("SELECT key, vector FROM vectors"))

        missing = {key: text for key, text in zip(keys, texts, strict=True) if key not in known}
        if missing:
            fresh = dict(zip(missing, _rows(Embedder().embed(list(missing.values()))), strict=True))
            known |= fresh
            with connection:
                connection.executemany("INSERT INTO vectors VALUES (?, ?)", fresh.items())
    finally:
        connection.close()

    return [known[key] for key in keys]


def _key(text: str) -> str:
    return hashlib.sha256(f"{MODEL}\n{text}".encode()).hexdigest()


def _rows(vectors: Vectors) -> Iterable[bytes]:
    return (vector.astype(np.float32).tobytes() for vector in vectors)
