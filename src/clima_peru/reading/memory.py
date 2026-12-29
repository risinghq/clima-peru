"""Asks a model each question once, and keeps what it answered, word for word.

A model does not answer the same way twice. With its answers kept, the rest of a reading is plain
code: running it again gives the same result, and asks only what changed.
"""

import hashlib
import json

from collections.abc import Set
from datetime import UTC, datetime
from pathlib import Path

import msgspec

from clima_peru.files import write_whole
from clima_peru.reading import codex


class Step[Answer](msgspec.Struct, frozen=True):
    """One thing a model is asked to do, the same way each time."""

    name: str
    model: str
    effort: str
    instructions: str
    answer: type[Answer]

    @property
    def told(self) -> bytes:
        """All that decides how the model answers, but for the question."""
        told = {
            "step": self.name,
            "model": self.model,
            "effort": self.effort,
            "instructions": self.instructions,
            "schema": msgspec.json.schema(self.answer),
        }
        return json.dumps(told, sort_keys=True, ensure_ascii=False, indent=2).encode()

    @property
    def rules(self) -> str:
        """Changes when the model, its effort, its instructions or the form of its answer do."""
        return _short_hash(self.told, 12)


class Kept(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    """An answer as it came. The question holds the study's text, so only its hash is here."""

    step: str
    # Names the file in `rules/` with the model and what it was told.
    rules: str
    question: str
    date: str
    tokens_read: int
    tokens_written: int
    answer: str


class Memory:
    """The answers of the models, in a folder."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder

    def ask[Answer](self, step: Step[Answer], question: str, attempt: int = 1) -> Answer:
        """What the model answers, or answered when it was asked the same before.

        Another `attempt` asks again, for an answer that was in form but wrong.
        """
        hashed = _short_hash(question.encode(errors="replace"), 32)
        key = _short_hash(f"{step.rules} {hashed} {attempt}".encode(), 32)
        file = self._folder / "answers" / key[:2] / f"{key}.json"
        if file.exists():
            kept = msgspec.json.decode(file.read_bytes(), type=Kept)
            return msgspec.json.decode(kept.answer, type=step.answer)

        reply = codex.ask(
            step.model,
            step.effort,
            step.instructions,
            question,
            msgspec.json.encode(msgspec.json.schema(step.answer)),
        )
        try:
            answer = msgspec.json.decode(reply.text, type=step.answer)
        except msgspec.DecodeError as error:
            raise codex.ModelError(str(error)) from error

        self._keep_rules(step)
        kept = Kept(
            step=step.name,
            rules=step.rules,
            question=hashed,
            date=datetime.now(UTC).date().isoformat(),
            tokens_read=reply.tokens_read,
            tokens_written=reply.tokens_written,
            answer=reply.text,
        )
        file.parent.mkdir(parents=True, exist_ok=True)
        write_whole(file, msgspec.json.encode(kept))
        return answer

    def _keep_rules[Answer](self, step: Step[Answer]) -> None:
        file = self._folder / "rules" / f"{step.rules}.json"
        if not file.exists():
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(step.told)


def _short_hash(body: bytes, length: int) -> str:
    return hashlib.sha256(body).hexdigest()[:length]


def kept_for(folder: Path, rules: Set[str]) -> list[Path]:
    """The files of the answers given under these rules, and of the rules themselves."""
    answers = [
        each
        for each in (folder / "answers").glob("*/*.json")
        if msgspec.json.decode(each.read_bytes(), type=Kept).rules in rules
    ]
    return answers + [each for each in (folder / "rules").glob("*.json") if each.stem in rules]
