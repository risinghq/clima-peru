"""Holds each explanation against its study, with a model that did not write it.

The judge sees only the passage of the quote, and the proof only knows whether a number is there.
The study is sent once, so the same question asks how it was made and what each finding is about.
"""

import re

from collections.abc import Sequence
from typing import Annotated

import msgspec

from clima_peru.finding_record import LINE_HYPHEN
from clima_peru.paper import Paper
from clima_peru.reading import instructions, models
from clima_peru.reading.codex import ModelError
from clima_peru.reading.excerpts import essentials_of
from clima_peru.reading.finding import Change, CheckedFinding, Passage, Response
from clima_peru.reading.memory import Memory, Step
from clima_peru.reading.proof import fault, passage_fault


CUT_WORD = re.compile(r"(?<=[^\W\d_])-\s*\n\s*(?=[^\W\d_])")


class Correction(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    errors: Annotated[list[str], msgspec.Meta(description="Empty when the study says it all")]
    explanation: Annotated[str, msgspec.Meta(description="Identical when there are no errors")]
    responses: list[Response]


class _Checked(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    corrections: list[Correction]
    method: Passage | None
    recommendations: list[Passage]
    limits: str | None


class Description(msgspec.Struct, frozen=True):
    """How a study was made, what it advises and what it cannot say."""

    method: Passage | None = None
    recommendations: Sequence[Passage] = ()
    limits: str | None = None


CHECK = Step("check", models.CHECKER, "low", instructions.CHECK, _Checked)


def check(
    memory: Memory,
    paper: Paper,
    text: str,
    findings: Sequence[CheckedFinding],
    changes: list[Change],
) -> tuple[list[CheckedFinding], Description]:
    """The findings, without what the study does not say, and what the study says of itself."""
    listed = "\n\n".join(
        f"## Hallazgo {number}\nmessage: {each.message}\nexplanation: {each.explanation}\n"
        f"quote: {each.quote}"
        for number, each in enumerate(findings, start=1)
    )
    study = essentials_of(text, [each.quote for each in findings])
    question = f"Título: {paper.title}\nAño: {paper.year}\n\n{listed}\n\n## Estudio\n{study}"
    answer = memory.ask(CHECK, question)
    if len(answer.corrections) != len(findings):
        message = f"{len(answer.corrections)} corrections for {len(findings)} findings"
        raise ModelError(message)

    checked = [
        msgspec.structs.replace(
            _corrected(paper, text, finding, correction, changes),
            responses=sorted(set(correction.responses)),
        )
        for finding, correction in zip(findings, answer.corrections, strict=True)
    ]

    method = _proven([answer.method] if answer.method else [], text, changes)
    if answer.method and not method:
        # Most often one letter of the quote was miscopied, and a second try gets it right.
        again = memory.ask(CHECK, question, attempt=2).method
        method = _proven([again] if again else [], text, changes)

    return checked, Description(
        method=method[0] if method else None,
        recommendations=_proven(answer.recommendations, text, changes),
        limits=answer.limits,
    )


def _corrected(
    paper: Paper, text: str, finding: CheckedFinding, correction: Correction, changes: list[Change]
) -> CheckedFinding:
    corrected = msgspec.structs.replace(finding, explanation=correction.explanation)
    if corrected == finding:
        return finding

    reason = fault(corrected, paper, text)
    outcome = f"not corrected, {reason}" if reason else "corrected"
    changes.append(Change(finding.message, f"{outcome}: {' '.join(correction.errors)}"))
    return finding if reason else corrected


def _proven(passages: Sequence[Passage], text: str, changes: list[Change]) -> list[Passage]:
    """The passages that the text of the study holds."""
    whole = [_in_one_line(each) for each in passages]
    pairs = [(each, passage_fault(each, text)) for each in whole]
    changes += [Change(each.text, f"dropped, {reason}") for each, reason in pairs if reason]
    return [each for each, reason in pairs if reason is None]


def _in_one_line(passage: Passage) -> Passage:
    """The passage with the lines of its PDF joined, and the words they cut."""
    whole = CUT_WORD.sub("", passage.quote.replace(LINE_HYPHEN, "-"))
    return msgspec.structs.replace(passage, quote=" ".join(whole.split()))
