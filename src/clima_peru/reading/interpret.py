"""Brings the reading of one study up to date, from its text to labelled findings."""

from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any

import msgspec

from clima_peru.labels import REGIONS, TOPICS
from clima_peru.paper import Paper, study_of
from clima_peru.reading import instructions, models
from clima_peru.reading.check import CHECK, check
from clima_peru.reading.describe import DESCRIBE, Description, describe
from clima_peru.reading.excerpts import sections_of
from clima_peru.reading.explain import EXPLAIN, explain_again, is_repeated
from clima_peru.reading.files import fingerprint
from clima_peru.reading.finding import Change, Finding, Made, Reading, Source
from clima_peru.reading.judging import JUDGE, select
from clima_peru.reading.label import LABEL, label
from clima_peru.reading.memory import Memory, Step


class _Proposals(msgspec.Struct, forbid_unknown_fields=True):
    findings: list[Finding]


INTERPRET = Step("read", models.READER, "low", instructions.INTERPRET, _Proposals)

# In the order they run: each one works on what the ones before it left.
STEPS: tuple[Step[Any], ...] = (INTERPRET, JUDGE, EXPLAIN, CHECK, DESCRIBE, LABEL)
# A study that tells nothing has nothing to explain, describe or label.
SILENT_STEPS = STEPS[:2]


def steps_due(reading: Reading | None, text: str) -> list[str]:
    """The steps to run: from the first that is missing or ran with other rules, to the last."""
    if reading is None or reading.text != fingerprint(text):
        return [each.name for each in STEPS]

    for place, step in enumerate(STEPS if reading.findings else SILENT_STEPS):
        made = reading.made.get(step.name)
        if made is None or made.rules != step.rules:
            return [each.name for each in STEPS[place:]]
    return []


def bring_up_to_date(
    memory: Memory, paper: Paper, text: str, source: Source, earlier: Reading | None
) -> Reading:
    """The reading with today's rules. Earlier findings compete with the new ones."""
    due = steps_due(earlier, text)
    if earlier and not due:
        return earlier

    findings = earlier.findings if earlier else []
    changes = list(earlier.changes) if earlier else []
    if JUDGE.name in due:
        # The earlier ones go first, so on the same sentence the published finding stays.
        changes = list[Change]()
        candidates = [*findings, *propose(memory, INTERPRET, paper, text)]
        findings = select(memory, paper, text, candidates, changes)

    if findings and EXPLAIN.name in due:
        findings = [
            explain_again(memory, paper, text, each) if is_repeated(each) else each
            for each in findings
        ]
    if findings and CHECK.name in due:
        findings = check(memory, paper, text, findings, changes)

    said = _description(earlier) if earlier and findings else Description(None, [], None)
    if findings and DESCRIBE.name in due:
        said = describe(memory, paper, text, findings, changes)
    if findings and LABEL.name in due:
        findings = label(memory, findings)

    return Reading(
        study=study_of(paper),
        source=source,
        text=fingerprint(text),
        date=datetime.now(UTC).date().isoformat(),
        findings=findings,
        limits=said.limits,
        method=said.method,
        recommendations=said.recommendations,
        made={
            each.name: Made(each.model, each.rules)
            for each in (STEPS if findings else SILENT_STEPS)
        },
        changes=changes,
    )


def propose(memory: Memory, step: Step[_Proposals], paper: Paper, text: str) -> list[Finding]:
    """What a model finds in the whole text, one section after the other."""
    sections = sections_of(text)
    proposed: list[Finding] = []
    for number, section in enumerate(sections, start=1):
        question = f"Título: {paper.title}\nAño: {paper.year}\n\n{section}"
        if number > 1:
            # The first section opens with the abstract. The others need it to know the study.
            question = (
                f"Título: {paper.title}\nAño: {paper.year}\nResumen: {paper.abstract}\n\n"
                f"Parte {number} de {len(sections)} del texto:\n{section}"
            )
        proposed += memory.ask(step, question).findings

    return [_with_known_labels(each) for each in proposed]


def _description(reading: Reading) -> Description:
    return Description(reading.method, reading.recommendations, reading.limits)


def _with_known_labels(finding: Finding) -> Finding:
    return msgspec.structs.replace(
        finding,
        zones=_once(finding.zones),
        regions=_once(each for each in finding.regions if each in REGIONS),
        topics=_once(each for each in finding.topics if each in TOPICS),
    )


def _once[Label](labels: Iterable[Label]) -> list[Label]:
    return list(dict.fromkeys(labels))
