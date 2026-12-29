"""A model asked apart from the reader weighs each finding against the passage it cites."""

from collections.abc import Sequence
from typing import Annotated, Literal

import msgspec

from clima_peru.paper import Paper
from clima_peru.reading.codex import ask
from clima_peru.reading.excerpts import passage_of
from clima_peru.reading.finding import CheckedFinding, Finding, Interest
from clima_peru.reading.instructions import JUDGE


EFFORT = "low"


class Verdict(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    decision: Literal["publicar", "descartar"]
    reason: Annotated[str, msgspec.Meta(description="Why it is dropped or changed, or empty")]
    message: Annotated[str, msgspec.Meta(description="The message, corrected only where false")]
    explanation: Annotated[
        str,
        msgspec.Meta(description="The explanation, corrected only where false; never the message"),
    ]
    interest: Interest


class _Verdicts(msgspec.Struct, forbid_unknown_fields=True):
    verdicts: list[Verdict]


def judge(paper: Paper, text: str, findings: Sequence[Finding], model: str) -> list[Verdict]:
    """One verdict for each finding, in the same order."""
    blocks = [
        f"## Hallazgo {number}\nmessage: {each.message}\nexplanation: {each.explanation}\n"
        f"figure: {_figure(each)}\nkind: {each.kind}\nquote: {each.quote}\n"
        f"pasaje del estudio: {passage_of(text, each.quote)}"
        for number, each in enumerate(findings, start=1)
    ]
    question = f"Título: {paper.title}\nAño: {paper.year}\n\n" + "\n\n".join(blocks)
    return ask(model, EFFORT, JUDGE, question, _Verdicts).verdicts


def apply(verdict: Verdict, finding: Finding) -> CheckedFinding:
    fields = msgspec.structs.asdict(finding)
    fields |= {
        "message": verdict.message,
        "explanation": verdict.explanation,
        "interest": verdict.interest,
    }
    return CheckedFinding(**fields)


def _figure(finding: Finding) -> str:
    return f"{finding.figure.value} ({finding.figure.meaning})" if finding.figure else "ninguna"
