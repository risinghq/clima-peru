"""Holds each explanation against its study, with a model that did not write it.

The judge sees only the passage of the quote, and the proof only knows whether a number is there.
"""

from collections.abc import Sequence
from typing import Annotated

import msgspec

from clima_peru.paper import Paper
from clima_peru.reading import instructions, models
from clima_peru.reading.codex import ModelError
from clima_peru.reading.excerpts import essentials_of
from clima_peru.reading.finding import Change, CheckedFinding
from clima_peru.reading.memory import Memory, Step
from clima_peru.reading.proof import fault


class Correction(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    errors: Annotated[list[str], msgspec.Meta(description="Empty when the study says it all")]
    explanation: Annotated[str, msgspec.Meta(description="Identical when there are no errors")]


class _Corrections(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    corrections: list[Correction]


CHECK = Step("check", models.CHECKER, "low", instructions.CHECK, _Corrections)


def check(
    memory: Memory,
    paper: Paper,
    text: str,
    findings: Sequence[CheckedFinding],
    changes: list[Change],
) -> list[CheckedFinding]:
    """The same findings, without what their explanations say and the study does not."""
    listed = "\n\n".join(
        f"## Hallazgo {number}\nmessage: {each.message}\nexplanation: {each.explanation}\n"
        f"quote: {each.quote}"
        for number, each in enumerate(findings, start=1)
    )
    study = essentials_of(text, [each.quote for each in findings])
    question = f"Título: {paper.title}\nAño: {paper.year}\n\n{listed}\n\n## Estudio\n{study}"
    corrections = memory.ask(CHECK, question).corrections
    if len(corrections) != len(findings):
        message = f"{len(corrections)} corrections for {len(findings)} findings"
        raise ModelError(message)

    return [
        _corrected(paper, text, finding, correction, changes)
        for finding, correction in zip(findings, corrections, strict=True)
    ]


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
