"""Brings the reading of one study up to date, from its text to checked findings."""

from collections.abc import Iterable, Sequence
from datetime import UTC, datetime
from typing import Any

import msgspec

from clima_peru.labels import REGIONS, TOPICS
from clima_peru.paper import Paper, study_of
from clima_peru.reading import instructions, models
from clima_peru.reading.check import CHECK, Description, check
from clima_peru.reading.codex import ModelError
from clima_peru.reading.excerpts import sections_of
from clima_peru.reading.explain import EXPLAIN, explain_again, is_repeated
from clima_peru.reading.files import fingerprint
from clima_peru.reading.finding import Change, Finding, Made, Reading, Source
from clima_peru.reading.judging import JUDGE, select
from clima_peru.reading.memory import Memory, Step


class _Proposals(msgspec.Struct, forbid_unknown_fields=True):
    findings: list[Finding]


class _StudyProposals(msgspec.Struct, forbid_unknown_fields=True):
    number: int
    findings: list[Finding]


class _ManyProposals(msgspec.Struct, forbid_unknown_fields=True):
    studies: list[_StudyProposals]


INTERPRET = Step("read", models.READER, "low", instructions.INTERPRET, _Proposals)
# The same step for abstracts, which are shorter than the instructions, so several share them.
INTERPRET_MANY = Step("read", models.READER, "low", instructions.INTERPRET_MANY, _ManyProposals)

# In the order they run: each one works on what the ones before it left.
_AFTER_READING: tuple[Step[Any], ...] = (JUDGE, EXPLAIN, CHECK)


def steps_of(source: Source, *, silent: bool = False) -> tuple[Step[Any], ...]:
    """The steps of a study. One that tells nothing has nothing to explain or check."""
    first = INTERPRET if source == "full" else INTERPRET_MANY
    return (first, JUDGE) if silent else (first, *_AFTER_READING)


def steps_due(reading: Reading | None, text: str, source: Source) -> list[str]:
    """The steps to run: from the first that is missing or ran with other rules, to the last."""
    steps = steps_of(source)
    if reading is None or reading.text != fingerprint(text):
        return [each.name for each in steps]

    for place, step in enumerate(steps_of(source, silent=not reading.findings)):
        made = reading.made.get(step.name)
        if made is None or made.rules != step.rules:
            return [each.name for each in steps[place:]]
    return []


def bring_up_to_date(
    memory: Memory,
    paper: Paper,
    text: str,
    source: Source,
    earlier: Reading | None,
    proposed: Sequence[Finding] | None = None,
) -> Reading:
    """The reading with today's rules. Earlier findings compete with the new ones.

    `proposed` is what the reader found, when it read the study along with others.
    """
    due = steps_due(earlier, text, source)
    if earlier and not due:
        return earlier

    findings = earlier.findings if earlier else []
    changes = list(earlier.changes) if earlier else []
    if JUDGE.name in due:
        if proposed is None:
            proposed = _propose(memory, paper, text, source)
        # The earlier ones go first, so on the same sentence the published finding stays.
        changes = list[Change]()
        findings = select(memory, paper, text, [*findings, *proposed], changes)

    if EXPLAIN.name in due:
        findings = [
            explain_again(memory, paper, text, each) if is_repeated(each) else each
            for each in findings
        ]
    said = Description()
    if findings:
        findings, said = check(memory, paper, text, findings, changes)

    return Reading(
        study=study_of(paper),
        source=source,
        text=fingerprint(text),
        date=datetime.now(UTC).date().isoformat(),
        findings=findings,
        limits=said.limits,
        method=said.method,
        recommendations=list(said.recommendations),
        made={
            each.name: Made(each.model, each.rules)
            for each in steps_of(source, silent=not findings)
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


def propose_from_abstracts(memory: Memory, papers: Sequence[Paper]) -> list[list[Finding]]:
    """What the reader finds in each abstract, asked about all of them at once."""
    question = "\n\n".join(
        f"## Estudio {number}\nTítulo: {each.title}\nAño: {each.year}\n\n{each.abstract}"
        for number, each in enumerate(papers, start=1)
    )
    studies = memory.ask(INTERPRET_MANY, question).studies
    if [each.number for each in studies] != list(range(1, len(papers) + 1)):
        message = f"{len(studies)} answers for {len(papers)} abstracts, or out of order"
        raise ModelError(message)

    return [[_with_known_labels(each) for each in study.findings] for study in studies]


def _propose(memory: Memory, paper: Paper, text: str, source: Source) -> list[Finding]:
    if source == "full":
        return propose(memory, INTERPRET, paper, text)
    return propose_from_abstracts(memory, [paper])[0]


def _with_known_labels(finding: Finding) -> Finding:
    return msgspec.structs.replace(
        finding,
        zones=_once(finding.zones),
        regions=_once(each for each in finding.regions if each in REGIONS),
        topics=_once(each for each in finding.topics if each in TOPICS),
    )


def _once[Label](labels: Iterable[Label]) -> list[Label]:
    return list(dict.fromkeys(labels))
