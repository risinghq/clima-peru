"""The meaning of every finding as a vector, kept in git like the findings themselves.

A build and a deploy then call no model. Only `clima embed` and `clima answer` do.
"""

import base64
import hashlib
import json
import subprocess
import tempfile

from collections.abc import Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import msgspec
import numpy as np

from numpy.typing import NDArray

from clima_peru.files import write_whole
from clima_peru.finding_record import FindingRecord


class Model(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    """How a text becomes a vector."""

    name: str
    dimensions: int
    # A component is stored in one byte as this many times its value. None is above 0.4.
    scale: int
    # The model was trained to tell a document from a question by these words.
    document_prefix: str
    question_prefix: str


# The Worker reads the same file, because a question must become a vector the same way.
MODEL = msgspec.json.decode(
    (Path(__file__).parents[2] / "vectors" / "model.json").read_bytes(), type=Model
)
LARGEST = 127

BATCH_SIZE = 32
CALLS_AT_ONCE = 6
CALL_SECONDS = 120

# One row for each text, each component in a byte.
Vectors = NDArray[np.int8]


class VectorError(RuntimeError):
    """A finding has no vector, or the model gave none."""


def text_of(record: FindingRecord) -> str:
    """What the vector of a finding covers."""
    return f"{record.finding.message} {record.finding.explanation}"


def embed_findings(records: Sequence[FindingRecord], file: Path, profile: str | None) -> int:
    """Embed the findings whose text has no vector yet, and drop the vectors no text uses."""
    known = _read(file)
    texts = {_key(text): text for text in map(text_of, records)}
    missing = [key for key in texts if key not in known]

    prompts = [MODEL.document_prefix + texts[key] for key in missing]
    fresh = dict(zip(missing, _embed(prompts, profile), strict=True))
    _write(file, {key: known[key] if key in known else fresh[key] for key in texts})
    return len(missing)


def vectors_of(records: Sequence[FindingRecord], file: Path) -> Vectors:
    """The vector of each finding, in the same order."""
    known = _read(file)
    try:
        rows = [known[_key(text_of(each))] for each in records]
    except KeyError as error:
        message = f"{file} lacks the vector of a new or corrected finding. Run `clima embed`."
        raise VectorError(message) from error
    return np.stack(rows)


def embed_questions(questions: Sequence[str], profile: str | None) -> Vectors:
    prompts = [MODEL.question_prefix + question for question in questions]
    return np.stack(_embed(prompts, profile))


def similarities(vectors: Vectors, others: Vectors) -> NDArray[np.float32]:
    """The cosine of each vector with each of the others."""
    products = vectors.astype(np.float32) @ others.astype(np.float32).T
    return products / np.float32(MODEL.scale**2)


def nearest(near: NDArray[np.float32], limit: int) -> list[int]:
    """The places of the highest values, best first."""
    places: list[int] = np.argsort(-near)[:limit].tolist()
    return places


def _key(text: str) -> str:
    return hashlib.sha256(f"{MODEL.name}\n{text}".encode()).hexdigest()[:16]


def _read(file: Path) -> dict[str, Vectors]:
    if not file.exists():
        return {}
    lines = (line.split() for line in file.read_text().splitlines())
    return {key: np.frombuffer(base64.b64decode(row), dtype=np.int8) for key, row in lines}


def _write(file: Path, vectors: Mapping[str, Vectors]) -> None:
    """One line for each vector, in the order of the keys, so git stores only what changed."""
    lines = (f"{key} {base64.b64encode(vectors[key]).decode()}\n" for key in sorted(vectors))
    file.parent.mkdir(parents=True, exist_ok=True)
    write_whole(file, "".join(lines).encode())


def _embed(prompts: Sequence[str], profile: str | None) -> list[Vectors]:
    batches = [prompts[start : start + BATCH_SIZE] for start in range(0, len(prompts), BATCH_SIZE)]

    def ask(batch: Sequence[str]) -> list[list[float]]:
        return _ask(batch, profile)

    with ThreadPoolExecutor(CALLS_AT_ONCE) as pool:
        answers = pool.map(ask, batches)
        return [_in_bytes(each) for answer in answers for each in answer]


def _ask(prompts: Sequence[str], profile: str | None) -> list[list[float]]:
    """One call to Workers AI, with the account the Cloudflare CLI is logged in to."""
    with tempfile.NamedTemporaryFile("w", prefix="clima-embed-", suffix=".json") as body:
        json.dump({"input": prompts, "dimensions": MODEL.dimensions}, body)
        body.flush()
        account = ("--profile", profile) if profile else ()
        done = subprocess.run(
            ["cf", *account, "--quiet", "ai", "run", MODEL.name, "--body", f"@{body.name}"],
            capture_output=True,
            text=True,
            timeout=CALL_SECONDS,
            check=False,
        )

    if done.returncode:
        raise VectorError((done.stderr or done.stdout)[:300])
    answer = json.loads(done.stdout)
    return [each["embedding"] for each in answer.get("result", answer)["data"]]


def _in_bytes(vector: Iterable[float]) -> Vectors:
    row = np.array(vector, dtype=np.float32)
    unit = row / np.linalg.norm(row)
    return np.clip(np.round(unit * MODEL.scale), -LARGEST, LARGEST).astype(np.int8)
