"""Writes the answer to a question from the findings that speak of it."""

from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

import msgspec

from clima_peru.answering import instructions
from clima_peru.answering.answer import Answer, Statement
from clima_peru.answering.proof import fault
from clima_peru.answering.questions import QUESTIONS, Question
from clima_peru.files import write_whole
from clima_peru.finding_record import FindingRecord
from clima_peru.jobs import run_jobs
from clima_peru.reading import models
from clima_peru.reading.codex import ModelError
from clima_peru.reading.finding import Reading
from clima_peru.reading.memory import Memory, Step


WRITERS = 6
# The question and each thing it looks for bring this many findings.
FINDINGS_PER_SEARCH = 30
# How many times a short answer may be refused before the question is left without one.
DRAFTS = 3

Search = Callable[[str, int], Sequence[FindingRecord]]


class _Draft(msgspec.Struct, forbid_unknown_fields=True):
    short: Statement
    known: list[Statement]
    disputed: list[Statement]
    missing: list[Statement]
    actions: list[Statement]


class _Verdict(msgspec.Struct, forbid_unknown_fields=True):
    supported: bool
    reason: str


class _Verdicts(msgspec.Struct, forbid_unknown_fields=True):
    verdicts: list[_Verdict]


WRITE = Step("answer", models.READER, "medium", instructions.ANSWER, _Draft)
CHECK = Step("check answer", models.JUDGE, "medium", instructions.CHECK, _Verdicts)


def write_answers(
    memory: Memory, readings: Sequence[Reading], search: Search, answers: Path
) -> int:
    """Write each answer that has no file yet. One that fails is left for the next run."""
    answers.mkdir(parents=True, exist_ok=True)
    by_study = {each.study.id: each for each in readings}
    waiting = [each for each in QUESTIONS if not (answers / f"{each.slug}.json").exists()]

    def write(question: Question) -> str:
        answer, notes = _answer(memory, question, _gather(question, search), by_study)
        body = msgspec.json.format(msgspec.json.encode(answer), indent=2)
        write_whole(answers / f"{question.slug}.json", body + b"\n")
        return "\n    ".join([f"{len(answer.known)} known", *notes])

    return run_jobs(waiting, write, WRITERS, name=lambda question: question.slug)


def load_answers(answers: Path) -> list[Answer]:
    """The answers in the order of the questions."""
    order = {question.slug: place for place, question in enumerate(QUESTIONS)}
    found = [msgspec.json.decode(each.read_bytes(), type=Answer) for each in answers.glob("*.json")]
    return sorted(found, key=lambda answer: order[answer.slug])


def _gather(question: Question, search: Search) -> dict[str, FindingRecord]:
    phrases = (question.text, *question.looks_for)
    return {each.id: each for phrase in phrases for each in search(phrase, FINDINGS_PER_SEARCH)}


def _answer(
    memory: Memory,
    question: Question,
    findings: Mapping[str, FindingRecord],
    readings: Mapping[str, Reading],
) -> tuple[Answer, list[str]]:
    # A model that copies an id made of random letters can write another one. It copies "12" well.
    numbered = {str(number): each for number, each in enumerate(findings.values(), start=1)}
    evidence = "\n\n".join(
        _evidence(number, each, readings[each.study_id]) for number, each in numbered.items()
    )
    asked = f"Pregunta: {question.text}\n\n{evidence}"
    draft, supported, notes = _draft_that_holds(memory, asked, numbered, readings)

    def with_ids(statement: Statement) -> Statement:
        ids = [numbered[number].id for number in statement.findings]
        return Statement(text=statement.text, findings=ids)

    def keep(statements: list[Statement]) -> list[Statement]:
        return [with_ids(each) for each in statements if each in supported]

    answer = Answer(
        slug=question.slug,
        question=question.text,
        short=with_ids(draft.short),
        known=keep(draft.known),
        disputed=keep(draft.disputed),
        missing=keep(draft.missing),
        actions=keep(draft.actions),
        writer=WRITE.model,
        date=datetime.now(UTC).date().isoformat(),
        checker=CHECK.model,
        rules={"write": WRITE.rules, "check": CHECK.rules},
    )
    return answer, notes


def _draft_that_holds(
    memory: Memory,
    question: str,
    findings: Mapping[str, FindingRecord],
    readings: Mapping[str, Reading],
) -> tuple[_Draft, list[Statement], list[str]]:
    """A draft whose short answer holds, its statements that do, and notes on the others.

    The writer is told why a short answer was refused. Asked the same again, the memory would
    only repeat the refused one.
    """
    asked = question
    refused = ""
    for _ in range(DRAFTS):
        draft = memory.ask(WRITE, asked)
        notes: list[str] = []
        supported = _supported(memory, draft, findings, readings, notes)
        if draft.short in supported:
            return draft, supported, notes

        refused = next(each for each in notes if each.endswith(draft.short.text))
        asked = (
            f"{asked}\n\nUn revisor rechazó esta respuesta corta: {draft.short.text}\n"
            f"Su motivo: {refused}\n"
            "Escribe la respuesta de nuevo. En la corta, di solo lo que sostienen sus hallazgos."
        )

    message = f"the short answer does not hold: {refused}"
    raise ModelError(message)


def _supported(
    memory: Memory,
    draft: _Draft,
    findings: Mapping[str, FindingRecord],
    readings: Mapping[str, Reading],
    notes: list[str],
) -> list[Statement]:
    """The statements that code proves and a second model finds in the findings they cite."""
    statements = [draft.short, *draft.known, *draft.disputed, *draft.missing, *draft.actions]
    faults = [(each, fault(each, findings)) for each in statements]
    notes += [f"dropped, {reason}: {each.text}" for each, reason in faults if reason]
    proven = [each for each, reason in faults if not reason]

    asked = "\n\n".join(
        _claim(place, each, findings, readings) for place, each in enumerate(proven, start=1)
    )
    verdicts = memory.ask(CHECK, asked).verdicts
    if len(verdicts) != len(proven):
        message = f"{len(verdicts)} verdicts for {len(proven)} statements"
        raise ModelError(message)

    pairs = list(zip(verdicts, proven, strict=True))
    notes += [
        f"dropped, {verdict.reason}: {each.text}"
        for verdict, each in pairs
        if not verdict.supported
    ]
    return [each for verdict, each in pairs if verdict.supported]


def _evidence(number: str, record: FindingRecord, reading: Reading) -> str:
    finding = record.finding
    source = "texto completo" if reading.source == "full" else "solo el resumen"
    lines = [
        f"[{number}] {finding.message}",
        f"Explicación: {finding.explanation}",
        f"Cifra: {finding.figure.value}, {finding.figure.meaning}" if finding.figure else "",
        f"Tipo: {finding.kind}. Lugar: {finding.place}. Periodo: {finding.period}.",
        f"Estudio de {reading.study.year}, leído de {source}.",
        f"Límites del estudio: {reading.limits}" if reading.limits else "",
    ]
    return "\n".join(line for line in lines if line)


def _claim(
    place: int,
    statement: Statement,
    findings: Mapping[str, FindingRecord],
    readings: Mapping[str, Reading],
) -> str:
    # The checker reads what the writer read, and the quote besides.
    cited = [(number, findings[number]) for number in statement.findings]
    support = "\n\n".join(
        f"{_evidence(number, each, readings[each.study_id])}\nCita: «{each.finding.quote}»"
        for number, each in cited
    )
    return f"{place}. Afirmación: {statement.text}\nHallazgos citados:\n{support}"
