"""Writes the answer to a question from the findings that speak of it."""

from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from subprocess import TimeoutExpired

import msgspec

from clima_peru.answering.answer import Answer, Statement
from clima_peru.answering.instructions import ANSWER, CHECK
from clima_peru.answering.proof import fault
from clima_peru.answering.questions import QUESTIONS, Question
from clima_peru.finding_record import FindingRecord
from clima_peru.reading.codex import ModelError, ask
from clima_peru.reading.finding import Reading


WRITER = "gpt-6.1-terra"
CHECKER = "gpt-5.6-luna"
EFFORT = "medium"

WRITERS = 6
# The question and each thing it looks for bring this many findings.
FINDINGS_PER_SEARCH = 30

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


def write_answers(readings: Sequence[Reading], search: Search, answers: Path) -> None:
    """Write each answer that has no file yet. One that fails is left for the next run."""
    answers.mkdir(parents=True, exist_ok=True)
    by_study = {each.study.id: each for each in readings}
    waiting = [each for each in QUESTIONS if not (answers / f"{each.slug}.json").exists()]

    with ThreadPoolExecutor(WRITERS) as pool:
        running = {
            pool.submit(_answer, question, _gather(question, search), by_study): question
            for question in waiting
        }
        for future in as_completed(running):
            question = running[future]
            try:
                answer, notes = future.result()
            except (ModelError, OSError, TimeoutExpired) as error:
                print(f"{question.slug} failed: {error}", flush=True)
                continue

            body = msgspec.json.format(msgspec.json.encode(answer), indent=2)
            (answers / f"{question.slug}.json").write_bytes(body + b"\n")
            print("\n    ".join([f"{question.slug} {len(answer.known)} known", *notes]), flush=True)


def load_answers(answers: Path) -> list[Answer]:
    """The answers in the order of the questions."""
    order = {question.slug: place for place, question in enumerate(QUESTIONS)}
    found = [msgspec.json.decode(each.read_bytes(), type=Answer) for each in answers.glob("*.json")]
    return sorted(found, key=lambda answer: order[answer.slug])


def _gather(question: Question, search: Search) -> dict[str, FindingRecord]:
    phrases = (question.text, *question.looks_for)
    return {each.id: each for phrase in phrases for each in search(phrase, FINDINGS_PER_SEARCH)}


def _answer(
    question: Question, findings: Mapping[str, FindingRecord], readings: Mapping[str, Reading]
) -> tuple[Answer, list[str]]:
    # A model that copies an id made of random letters can write another one. It copies "12" well.
    numbered = {str(number): each for number, each in enumerate(findings.values(), start=1)}
    evidence = "\n\n".join(
        _evidence(number, each, readings[each.study_id]) for number, each in numbered.items()
    )
    draft = ask(WRITER, EFFORT, ANSWER, f"Pregunta: {question.text}\n\n{evidence}", _Draft)

    notes: list[str] = []
    supported = _supported(draft, numbered, readings, notes)
    if draft.short not in supported:
        message = f"the short answer does not hold: {'; '.join(notes)}"
        raise ModelError(message)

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
        writer=WRITER,
        date=datetime.now(UTC).date().isoformat(),
    )
    return answer, notes


def _supported(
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
    verdicts = ask(CHECKER, EFFORT, CHECK, asked, _Verdicts).verdicts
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
