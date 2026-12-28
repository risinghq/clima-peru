"""Turns the text of one paper into findings in plain Spanish."""

from collections.abc import Sequence
from datetime import UTC, datetime

import msgspec

from clima_peru.labels import REGIONS, TOPICS
from clima_peru.paper import Paper, study_of
from clima_peru.reading.check import check
from clima_peru.reading.codex import ModelError, ask
from clima_peru.reading.excerpts import fitted
from clima_peru.reading.explain import explain_again, is_repeated
from clima_peru.reading.finding import CheckedFinding, Finding, Reading, Source
from clima_peru.reading.instructions import INTERPRET
from clima_peru.reading.judge import Verdict, apply, judge
from clima_peru.reading.proof import fault


READER = "gpt-5.6-luna"
JUDGE = "gpt-6.1-terra"
EFFORT = "medium"


class _Answer(msgspec.Struct, forbid_unknown_fields=True):
    findings: list[Finding]
    limits: str | None


class Interpretation(msgspec.Struct, frozen=True):
    reading: Reading
    # The message of each finding that was dropped or changed, with the reason.
    notes: list[tuple[str, str]]


def interpret(paper: Paper, text: str, source: Source) -> Interpretation:
    question = f"Título: {paper.title}\nAño: {paper.year}\n\n{fitted(text)}"
    answer = ask(READER, EFFORT, INTERPRET, question, _Answer)

    notes: list[tuple[str, str]] = []
    proven = [each for each in answer.findings if _holds(each, paper, text, notes)]
    judged = _explained(paper, text, _judged(paper, text, proven, notes)) if proven else []

    reading = Reading(
        study=study_of(paper),
        source=source,
        reader=READER,
        judge=JUDGE,
        date=datetime.now(UTC).date().isoformat(),
        findings=[_known_labels(each) for each in judged],
        limits=answer.limits,
    )
    checked = check_reading(paper, text, reading)
    return Interpretation(checked.reading, notes + checked.notes)


def judge_again(paper: Paper, text: str, reading: Reading) -> Interpretation:
    """The same reading with only the findings that pass today's judge."""
    notes: list[tuple[str, str]] = []
    passed = _judged(paper, text, reading.findings, notes)

    judged = msgspec.structs.replace(
        reading,
        judge=JUDGE,
        date=datetime.now(UTC).date().isoformat(),
        findings=passed,
        checker=None,
    )
    return Interpretation(judged, notes)


def explain_repeated(paper: Paper, text: str, reading: Reading) -> Reading:
    """The same reading, with a new explanation where the old one repeats the message."""
    explained = _explained(paper, text, reading.findings)
    return msgspec.structs.replace(reading, findings=explained, checker=None)


def check_reading(paper: Paper, text: str, reading: Reading) -> Interpretation:
    """The same reading, with what its explanations say and the study does not corrected."""
    notes: list[tuple[str, str]] = []
    findings = [_corrected(paper, text, each, notes) for each in reading.findings]

    checked = msgspec.structs.replace(reading, findings=findings, checker=JUDGE)
    return Interpretation(checked, notes)


def _corrected(
    paper: Paper, text: str, finding: CheckedFinding, notes: list[tuple[str, str]]
) -> CheckedFinding:
    correction = check(paper, text, finding, JUDGE)
    corrected = msgspec.structs.replace(finding, explanation=correction.explanation)
    if corrected == finding:
        return finding

    reason = fault(corrected, paper, text)
    outcome = f"not corrected, {reason}" if reason else "corrected"
    notes.append((finding.message, f"{outcome}: {' '.join(correction.errors)}"))
    return finding if reason else corrected


def _explained(paper: Paper, text: str, findings: Sequence[CheckedFinding]) -> list[CheckedFinding]:
    return [
        explain_again(paper, text, each, READER) if is_repeated(each) else each for each in findings
    ]


def _judged(
    paper: Paper, text: str, findings: Sequence[Finding], notes: list[tuple[str, str]]
) -> list[CheckedFinding]:
    verdicts = judge(paper, text, findings, JUDGE)
    if len(verdicts) != len(findings):
        message = f"{len(verdicts)} verdicts for {len(findings)} findings"
        raise ModelError(message)

    pairs = list(zip(verdicts, findings, strict=True))
    notes += [(each.message, _note(verdict)) for verdict, each in pairs if verdict.reason]
    kept = [apply(verdict, each) for verdict, each in pairs if verdict.decision == "publicar"]
    # The judge may have changed the words, so the numbers are proven again.
    return [each for each in kept if _holds(each, paper, text, notes)]


def _holds(finding: Finding, paper: Paper, text: str, notes: list[tuple[str, str]]) -> bool:
    reason = fault(finding, paper, text)
    if reason:
        notes.append((finding.message, f"dropped, {reason}"))
    return reason is None


def _note(verdict: Verdict) -> str:
    return f"{verdict.decision}, {verdict.reason} -> {verdict.message}"


def _known_labels(finding: CheckedFinding) -> CheckedFinding:
    return msgspec.structs.replace(
        finding,
        regions=[each for each in finding.regions if each in REGIONS],
        topics=[each for each in finding.topics if each in TOPICS],
    )
