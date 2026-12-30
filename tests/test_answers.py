"""How a question gets its answer, with only the models and the search replaced."""

from pathlib import Path

import msgspec
import pytest

from clima_peru.answering import instructions, write
from clima_peru.answering.questions import QUESTIONS
from clima_peru.finding_record import records_of
from clima_peru.reading.codex import Reply
from clima_peru.reading.memory import Memory

from .conftest import GLACIER


TOO_MUCH = "Todos los glaciares del Perú perdieron casi la mitad de su tamaño."
HOLDS = "Un glaciar de la Cordillera Blanca perdió casi la mitad de su tamaño."
REASON = "El estudio midió un solo glaciar."


class Models:
    """A writer that claims too much until it is told so, and a checker that sees it."""

    def __init__(self, *, learns: bool) -> None:
        self.learns = learns
        self.drafts: list[str] = []

    def ask(self, _model: str, _effort: str, told: str, question: str, _schema: bytes) -> Reply:
        if told == instructions.ANSWER:
            self.drafts.append(question)
            short = HOLDS if self.learns and REASON in question else TOO_MUCH
            answer: dict[str, object] = {"short": {"text": short, "findings": ["1"]}}
            answer |= {part: [] for part in ("known", "disputed", "missing", "actions")}
        else:
            answer = {"verdicts": [{"supported": TOO_MUCH not in question, "reason": REASON}]}
        return Reply(msgspec.json.encode(answer).decode(), 1, 1)


def answer(folder: Path, monkeypatch: pytest.MonkeyPatch, models: Models) -> int:
    monkeypatch.setattr("clima_peru.reading.codex.ask", models.ask)
    monkeypatch.setattr(write, "QUESTIONS", QUESTIONS[:1])
    return write.write_answers(
        Memory(folder / "asked"),
        [GLACIER],
        lambda _phrase, _limit: records_of(GLACIER),
        folder / "answers",
    )


def test_a_refused_short_answer_is_written_again_with_the_reason(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    models = Models(learns=True)

    assert answer(tmp_path, monkeypatch, models) == 0
    (written,) = write.load_answers(tmp_path / "answers")
    assert written.short.text == HOLDS
    assert len(models.drafts) == 2


def test_a_question_whose_short_answer_never_holds_is_left_without_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    models = Models(learns=False)

    assert answer(tmp_path, monkeypatch, models) == 1
    assert not write.load_answers(tmp_path / "answers")
    assert len(models.drafts) == write.DRAFTS
