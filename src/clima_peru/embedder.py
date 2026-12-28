"""Turns text into unit vectors with a small multilingual model."""

import os

from collections.abc import Sequence
from typing import Any


# onnxruntime reports its use to Microsoft unless this is set before its import.
os.environ["ORT_DISABLE_TELEMETRY"] = "1"

import numpy as np
import onnxruntime  # pyright: ignore[reportMissingTypeStubs]

from huggingface_hub import hf_hub_download  # pyright: ignore[reportUnknownVariableType]
from numpy.typing import NDArray
from tokenizers import Tokenizer


Vectors = NDArray[np.float32]

# Spanish questions find English papers. It runs on a CPU in milliseconds.
MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

# The same model in the format onnxruntime reads. The commit is fixed, so the
# file that runs is the one that was tested.
ONNX_COPY = "Qdrant/paraphrase-multilingual-MiniLM-L12-v2-onnx-Q"
ONNX_COMMIT = "faf4aa4225822f3bc6376869cb1164e8e3feedd0"

DIMENSIONS = 384

# The model reads 128 tokens, about this many characters of Spanish.
READ_CHARACTERS = 600

BATCH_SIZE = 16


class Embedder:
    def __init__(self) -> None:
        # The tokenizer file already says where to cut a text and how to pad it.
        self._tokenizer = Tokenizer.from_file(_model_file("tokenizer.json")).compile()
        self._model: Any = onnxruntime.InferenceSession(
            _model_file("model_optimized.onnx"), providers=["CPUExecutionProvider"]
        )

    def embed(self, texts: Sequence[str]) -> Vectors:
        # Small batches of like length pad less, so they run faster.
        order = sorted(range(len(texts)), key=lambda place: len(texts[place]))

        vectors = np.empty((len(texts), DIMENSIONS), dtype=np.float32)
        for start in range(0, len(order), BATCH_SIZE):
            places = order[start : start + BATCH_SIZE]
            vectors[places] = self._means([texts[place][:READ_CHARACTERS] for place in places])
        return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)

    def _means(self, texts: list[str]) -> Vectors:
        """The mean of each text's token vectors, without the padding."""
        encoded = self._tokenizer.encode_batch(texts)
        tokens = np.array([each.ids for each in encoded], dtype=np.int64)
        mask = np.array([each.attention_mask for each in encoded], dtype=np.int64)

        given = {
            "input_ids": tokens,
            "attention_mask": mask,
            "token_type_ids": np.zeros_like(tokens),
        }
        token_vectors: Vectors = self._model.run(["last_hidden_state"], given)[0]

        real = mask[:, :, np.newaxis]
        means = (token_vectors * real).sum(axis=1) / real.sum(axis=1)
        return means.astype(np.float32)


def _model_file(name: str) -> str:
    return hf_hub_download(ONNX_COPY, name, revision=ONNX_COMMIT)
