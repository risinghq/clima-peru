"""An editor model, which wrote none of the findings, chooses the ones worth publishing.

It sees each finding with the passage it cites, those of an earlier reading among the new ones.
"""

from collections.abc import Sequence
from typing import Annotated, Literal

import msgspec

from clima_peru.paper import Paper
from clima_peru.reading import instructions, models
from clima_peru.reading.codex import ModelError
from clima_peru.reading.excerpts import passage_of
from clima_peru.reading.finding import Change, CheckedFinding, Finding, Interest
from clima_peru.reading.memory import Memory, Step
from clima_peru.reading.proof import fault, same_place


# More would bury the ones that matter, even in a thesis.
MOST = 4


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


JUDGE = Step("judge", models.JUDGE, "low", instructions.JUDGE, _Verdicts)


def select(
    memory: Memory, paper: Paper, text: str, findings: Sequence[Finding], changes: list[Change]
) -> list[CheckedFinding]:
    """The findings that hold, corrected where needed, the ones that matter most first."""
    candidates = _distinct([each for each in findings if _holds(each, paper, text, changes)])
    if not candidates:
        return []

    verdicts = memory.ask(JUDGE, _question(paper, text, candidates)).verdicts
    if len(verdicts) != len(candidates):
        message = f"{len(verdicts)} verdicts for {len(candidates)} findings"
        raise ModelError(message)

    pairs = list(zip(verdicts, candidates, strict=True))
    changes += [Change(each.message, _note(verdict)) for verdict, each in pairs if verdict.reason]
    passed = [
        _corrected(verdict, each) for verdict, each in pairs if verdict.decision == "publicar"
    ]
    # The judge may have changed the words, so the numbers are proven again.
    held = [each for each in passed if _holds(each, paper, text, changes)]

    ranked = sorted(held, key=lambda each: -each.interest)
    changes += [Change(each.message, "left out, others matter more") for each in ranked[MOST:]]
    return ranked[:MOST]


def _question(paper: Paper, text: str, findings: Sequence[Finding]) -> str:
    blocks = [
        f"## Hallazgo {number}\nmessage: {each.message}\nexplanation: {each.explanation}\n"
        f"figure: {_figure(each)}\nkind: {each.kind}\nquote: {each.quote}\n"
        f"pasaje del estudio: {passage_of(text, each.quote)}"
        for number, each in enumerate(findings, start=1)
    ]
    return f"Título: {paper.title}\nAño: {paper.year}\n\n" + "\n\n".join(blocks)


def _distinct(findings: Sequence[Finding]) -> list[Finding]:
    """The first finding of each sentence of the study."""
    kept: list[Finding] = []
    for each in findings:
        if not any(same_place(each.quote, other.quote) for other in kept):
            kept.append(each)
    return kept


def _holds(finding: Finding, paper: Paper, text: str, changes: list[Change]) -> bool:
    reason = fault(finding, paper, text)
    if reason:
        changes.append(Change(finding.message, f"dropped, {reason}"))
    return reason is None


def _corrected(verdict: Verdict, finding: Finding) -> CheckedFinding:
    fields = {name: getattr(finding, name) for name in Finding.__struct_fields__}
    fields |= {
        "message": verdict.message,
        "explanation": verdict.explanation,
        "interest": verdict.interest,
    }
    return CheckedFinding(**fields)


def _note(verdict: Verdict) -> str:
    return f"{verdict.decision}, {verdict.reason} -> {verdict.message}"


def _figure(finding: Finding) -> str:
    return f"{finding.figure.value} ({finding.figure.meaning})" if finding.figure else "ninguna"
