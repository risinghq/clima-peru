"""Turns text into unit vectors with a small multilingual model."""

from collections.abc import Sequence

import numpy as np

from fastembed import TextEmbedding
from numpy.typing import NDArray


Vectors = NDArray[np.float32]

# Spanish questions find English papers. It runs on a CPU in milliseconds.
MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


# The model reads 128 tokens, about this many characters of Spanish.
READ_CHARACTERS = 600


class Embedder:
    def __init__(self) -> None:
        self._model = TextEmbedding(MODEL)

    def embed(self, texts: Sequence[str]) -> Vectors:
        # Small batches of like length pad less, so they run faster.
        order = sorted(range(len(texts)), key=lambda place: len(texts[place]))
        ordered = (texts[place][:READ_CHARACTERS] for place in order)

        vectors = np.empty((len(texts), self._model.embedding_size), dtype=np.float32)
        vectors[order] = np.asarray(list(self._model.embed(ordered, batch_size=16)))
        return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
