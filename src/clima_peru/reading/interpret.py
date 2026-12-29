"""Turns the text of one paper into findings in plain Spanish."""

from collections.abc import Iterable, Sequence
from datetime import UTC, datetime
from itertools import islice

import msgspec

from clima_peru.labels import REGIONS, TOPICS
from clima_peru.paper import Paper, study_of
from clima_peru.reading import instructions
from clima_peru.reading.check import CHECK, check
from clima_peru.reading.codex import MODEL, ModelError, Step
from clima_peru.reading.describe import DESCRIBE, describe
from clima_peru.reading.excerpts import fitted
from clima_peru.reading.explain import EXPLAIN, explain_again, is_repeated
from clima_peru.reading.files import fingerprint
from clima_peru.reading.finding import Change, CheckedFinding, Finding, Passage, Reading, Source
from clima_peru.reading.judge import JUDGE, Verdict, apply, judge
from clima_peru.reading.label import LABEL, label
from clima_peru.reading.proof import fault, faults_of, passage_fault, proven


class _Answer(msgspec.Struct, forbid_unknown_fields=True):
    findings: list[Finding]
    limits: str | None


INTERPRET = Step(MODEL, "low", instructions.INTERPRET, _Answer)

# The rules each step runs with today, by the name a reading keeps them under.
RULES = {
    "read": INTERPRET.rules,
    "judge": JUDGE.rules,
    "explain": EXPLAIN.rules,
    "check": CHECK.rules,
    "describe": DESCRIBE.rules,
    "label": LABEL.rules,
}


def interpret(paper: Paper, text: str, source: Source) -> Reading:
    question = f"Título: {paper.title}\nAño: {paper.year}\n\n{fitted(text)}"
    answer = INTERPRET.ask(question)

    changes: list[Change] = []
    held = [each for each in answer.findings if _holds(each, paper, text, changes)]
    judged = _explained(paper, text, _judged(paper, text, held, changes)) if held else []

    reading = Reading(
        study=study_of(paper),
        source=source,
        reader=INTERPRET.model,
        judge=JUDGE.model,
        date=_today(),
        findings=[_known_labels(each) for each in judged],
        limits=answer.limits,
        text=fingerprint(text),
        rules=_with_rules({}, "read", "judge", "explain"),
        changes=changes,
    )
    return check_reading(paper, text, reading)


def keep_earlier(earlier: Reading, fresh: Reading, text: str) -> Reading:
    """The earlier reading, when a fresh one finds nothing and the text still proves it.

    Its findings passed every check. A new try with other quotes does not refute them.
    """
    held = proven(earlier, text)
    if not held.findings:
        return fresh

    dropped = [Change(wrote, f"dropped, {reason}") for wrote, reason in faults_of(earlier, text)]
    kept = [
        Change(each.message, f"kept, the reading of {fresh.date} found nothing")
        for each in held.findings
    ]
    return msgspec.structs.replace(
        held,
        study=fresh.study,
        source=fresh.source,
        text=fresh.text,
        changes=[*earlier.changes, *dropped, *kept],
    )


def judge_reading(paper: Paper, text: str, reading: Reading) -> Reading:
    """The same reading with only the findings that pass today's judge."""
    changes = list(reading.changes)
    passed = _judged(paper, text, reading.findings, changes)

    return msgspec.structs.replace(
        reading,
        judge=JUDGE.model,
        date=_today(),
        findings=passed,
        checker=None,
        rules=_with_rules(reading.rules, "judge"),
        changes=changes,
    )


def explain_reading(paper: Paper, text: str, reading: Reading) -> Reading:
    """The same reading, with a new explanation where the old one repeats the message."""
    return msgspec.structs.replace(
        reading,
        findings=_explained(paper, text, reading.findings),
        checker=None,
        rules=_with_rules(reading.rules, "explain"),
    )


def check_reading(paper: Paper, text: str, reading: Reading) -> Reading:
    """The same reading, with what its explanations say and the study does not corrected."""
    changes = list(reading.changes)
    findings = [_corrected(paper, text, each, changes) for each in reading.findings]

    return msgspec.structs.replace(
        reading,
        findings=findings,
        checker=CHECK.model,
        rules=_with_rules(reading.rules, "check"),
        changes=changes,
    )


def describe_reading(paper: Paper, text: str, reading: Reading) -> Reading:
    """The same reading with how the study was made and what it advises."""
    answer = describe(paper, text, reading.findings)

    changes = list(reading.changes)
    method = _proven([answer.method] if answer.method else [], text, changes)
    if answer.method and not method:
        # Most often one letter of the quote was miscopied, and a second try gets it right.
        again = describe(paper, text, reading.findings).method
        method = _proven([again] if again else [], text, changes)

    return msgspec.structs.replace(
        reading,
        method=method[0] if method else None,
        recommendations=_proven(answer.recommendations, text, changes),
        describer=DESCRIBE.model,
        rules=_with_rules(reading.rules, "describe"),
        changes=changes,
    )


def label_together(readings: Sequence[Reading]) -> list[Reading]:
    """The same readings, with the responses to climate change that each finding informs."""
    labelled = iter(label([finding for reading in readings for finding in reading.findings]))
    return [
        msgspec.structs.replace(
            reading,
            findings=list(islice(labelled, len(reading.findings))),
            labeller=LABEL.model,
            rules=_with_rules(reading.rules, "label"),
        )
        for reading in readings
    ]


def _today() -> str:
    return datetime.now(UTC).date().isoformat()


def _with_rules(rules: dict[str, str], *steps: str) -> dict[str, str]:
    return rules | {step: RULES[step] for step in steps}


def _proven(passages: Sequence[Passage], text: str, changes: list[Change]) -> list[Passage]:
    pairs = [(each, passage_fault(each, text)) for each in passages]
    changes += [Change(each.text, f"dropped, {reason}") for each, reason in pairs if reason]
    return [each for each, reason in pairs if reason is None]


def _corrected(
    paper: Paper, text: str, finding: CheckedFinding, changes: list[Change]
) -> CheckedFinding:
    correction = check(paper, text, finding)
    corrected = msgspec.structs.replace(finding, explanation=correction.explanation)
    if corrected == finding:
        return finding

    reason = fault(corrected, paper, text)
    outcome = f"not corrected, {reason}" if reason else "corrected"
    changes.append(Change(finding.message, f"{outcome}: {' '.join(correction.errors)}"))
    return finding if reason else corrected


def _explained(paper: Paper, text: str, findings: Sequence[CheckedFinding]) -> list[CheckedFinding]:
    return [explain_again(paper, text, each) if is_repeated(each) else each for each in findings]


def _judged(
    paper: Paper, text: str, findings: Sequence[Finding], changes: list[Change]
) -> list[CheckedFinding]:
    verdicts = judge(paper, text, findings)
    if len(verdicts) != len(findings):
        message = f"{len(verdicts)} verdicts for {len(findings)} findings"
        raise ModelError(message)

    pairs = list(zip(verdicts, findings, strict=True))
    changes += [Change(each.message, _note(verdict)) for verdict, each in pairs if verdict.reason]
    kept = [apply(verdict, each) for verdict, each in pairs if verdict.decision == "publicar"]
    # The judge may have changed the words, so the numbers are proven again.
    return [each for each in kept if _holds(each, paper, text, changes)]


def _holds(finding: Finding, paper: Paper, text: str, changes: list[Change]) -> bool:
    reason = fault(finding, paper, text)
    if reason:
        changes.append(Change(finding.message, f"dropped, {reason}"))
    return reason is None


def _note(verdict: Verdict) -> str:
    return f"{verdict.decision}, {verdict.reason} -> {verdict.message}"


def _known_labels(finding: CheckedFinding) -> CheckedFinding:
    return msgspec.structs.replace(
        finding,
        zones=_once(finding.zones),
        regions=_once(each for each in finding.regions if each in REGIONS),
        topics=_once(each for each in finding.topics if each in TOPICS),
    )


def _once[Label](labels: Iterable[Label]) -> list[Label]:
    return list(dict.fromkeys(labels))
