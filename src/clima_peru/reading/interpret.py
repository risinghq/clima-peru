"""Turns the text of one paper into findings in plain Spanish."""

from collections.abc import Sequence
from datetime import UTC, datetime

import msgspec

from clima_peru.labels import REGIONS, TOPICS
from clima_peru.paper import Paper, study_of
from clima_peru.reading.codex import ModelError, ask
from clima_peru.reading.finding import CheckedFinding, Finding, Reading, Source
from clima_peru.reading.instructions import INTERPRET
from clima_peru.reading.judge import Verdict, apply, judge
from clima_peru.reading.proof import fault


READER = "gpt-5.6-luna"
JUDGE = "gpt-6.1-terra"
EFFORT = "medium"

# About 20,000 tokens. A thesis is longer: its opening and its conclusions fit.
MAX_CHARACTERS = 80_000
OPENING_SHARE = 0.65


class _Answer(msgspec.Struct, forbid_unknown_fields=True):
    findings: list[Finding]
    limits: str | None


class Interpretation(msgspec.Struct, frozen=True):
    reading: Reading
    # The message of each finding that was dropped or changed, with the reason.
    notes: list[tuple[str, str]]


def interpret(paper: Paper, text: str, source: Source) -> Interpretation:
    question = f"Título: {paper.title}\nAño: {paper.year}\n\n{_fitted(text)}"
    answer = ask(READER, EFFORT, INTERPRET, question, _Answer)

    notes: list[tuple[str, str]] = []
    proven = [each for each in answer.findings if _holds(each, paper, text, notes)]
    checked = _judged(paper, text, proven, notes) if proven else []

    reading = Reading(
        study=study_of(paper),
        source=source,
        reader=READER,
        judge=JUDGE,
        date=datetime.now(UTC).date().isoformat(),
        findings=[_known_labels(each) for each in checked],
        limits=answer.limits,
    )
    return Interpretation(reading, notes)


def judge_again(paper: Paper, text: str, reading: Reading) -> Interpretation:
    """The same reading with only the findings that pass today's judge."""
    notes: list[tuple[str, str]] = []
    checked = _judged(paper, text, reading.findings, notes)

    judged = msgspec.structs.replace(
        reading, judge=JUDGE, date=datetime.now(UTC).date().isoformat(), findings=checked
    )
    return Interpretation(judged, notes)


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


def _fitted(text: str) -> str:
    if len(text) <= MAX_CHARACTERS:
        return text

    opening = int(MAX_CHARACTERS * OPENING_SHARE)
    return f"{text[:opening]}\n[…]\n{text[opening - MAX_CHARACTERS :]}"


def _known_labels(finding: CheckedFinding) -> CheckedFinding:
    return msgspec.structs.replace(
        finding,
        regions=[each for each in finding.regions if each in REGIONS],
        topics=[each for each in finding.topics if each in TOPICS],
    )
