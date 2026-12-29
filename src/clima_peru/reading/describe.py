"""Asks a model how a study was made, what it advises and what it cannot say."""

import re

from collections.abc import Sequence

import msgspec

from clima_peru.finding_record import LINE_HYPHEN
from clima_peru.paper import Paper
from clima_peru.reading import instructions, models
from clima_peru.reading.excerpts import essentials_of
from clima_peru.reading.finding import Change, CheckedFinding, Passage
from clima_peru.reading.memory import Memory, Step
from clima_peru.reading.proof import passage_fault


CUT_WORD = re.compile(r"(?<=[^\W\d_])-\s*\n\s*(?=[^\W\d_])")


class Description(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    method: Passage | None
    recommendations: list[Passage]
    limits: str | None


DESCRIBE = Step("describe", models.READER, "low", instructions.DESCRIBE, Description)


def describe(
    memory: Memory,
    paper: Paper,
    text: str,
    findings: Sequence[CheckedFinding],
    changes: list[Change],
) -> Description:
    """What the study says of itself, with only the passages that its text proves."""
    listed = "\n".join(
        f"{number}. {each.message} {each.explanation}"
        for number, each in enumerate(findings, start=1)
    )
    question = (
        f"Título: {paper.title}\nAño: {paper.year}\n\nHallazgos:\n{listed}\n\n"
        f"Estudio: {essentials_of(text, [each.quote for each in findings])}"
    )
    answer = memory.ask(DESCRIBE, question)

    method = _proven([answer.method] if answer.method else [], text, changes)
    if answer.method and not method:
        # Most often one letter of the quote was miscopied, and a second try gets it right.
        again = memory.ask(DESCRIBE, question, attempt=2).method
        method = _proven([again] if again else [], text, changes)

    return Description(
        method=method[0] if method else None,
        recommendations=_proven(answer.recommendations, text, changes),
        limits=answer.limits,
    )


def _proven(passages: Sequence[Passage], text: str, changes: list[Change]) -> list[Passage]:
    whole = [_in_one_line(each) for each in passages]
    pairs = [(each, passage_fault(each, text)) for each in whole]
    changes += [Change(each.text, f"dropped, {reason}") for each, reason in pairs if reason]
    return [each for each, reason in pairs if reason is None]


def _in_one_line(passage: Passage) -> Passage:
    """The passage with the lines of its PDF joined, and the words they cut."""
    whole = CUT_WORD.sub("", passage.quote.replace(LINE_HYPHEN, "-"))
    return msgspec.structs.replace(passage, quote=" ".join(whole.split()))
