"""Writes the explanation of a finding again when it repeats what stands above it."""

import re

from typing import Annotated

import msgspec

from clima_peru.labels import without_accents
from clima_peru.numbers import numbers_in
from clima_peru.paper import Paper
from clima_peru.reading import instructions, models
from clima_peru.reading.excerpts import passage_of
from clima_peru.reading.finding import CheckedFinding
from clima_peru.reading.memory import Memory, Step
from clima_peru.reading.proof import YEAR, fault


# The start of a study tells what it measured.
OPENING = 2_500
# Saying how the study knows and what it means takes at least this many words of its own.
MIN_NEW_WORDS = 6

WORD = re.compile(r"[a-zñ]{4,}")
# Enough of a word to join its forms, as in «redujo» and «reducción».
STEM = 4


class _Explanation(msgspec.Struct, forbid_unknown_fields=True):
    explanation: Annotated[str, msgspec.Meta(description="Two short sentences")]


EXPLAIN = Step("explain", models.READER, "low", instructions.EXPLAIN, _Explanation)


def is_repeated(finding: CheckedFinding) -> bool:
    """Whether the explanation adds little to the message, or gives a number read above it."""
    above = f"{finding.message} | {finding.figure.value if finding.figure else ''}"
    said = numbers_in(above) - set(YEAR.findall(above))
    added = _stems(finding.explanation) - _stems(finding.message)

    return len(added) < MIN_NEW_WORDS or bool(said & numbers_in(finding.explanation))


def explain_again(
    memory: Memory, paper: Paper, text: str, finding: CheckedFinding
) -> CheckedFinding:
    """The finding with a better explanation, or as it was when the new one is no better."""
    figure = finding.figure.value if finding.figure else "ninguna"
    question = (
        f"Título: {paper.title}\nAño: {paper.year}\n\n"
        f"message: {finding.message}\nfigure: {figure}\n"
        f"explanation: {finding.explanation}\nquote: {finding.quote}\n\n"
        f"Inicio del estudio: {text[:OPENING]}\n\n"
        f"Pasaje de la cita: {passage_of(text, finding.quote)}"
    )
    answer = memory.ask(EXPLAIN, question)

    better = msgspec.structs.replace(finding, explanation=answer.explanation)
    return finding if is_repeated(better) or fault(better, paper, text) else better


def _stems(text: str) -> set[str]:
    return {word[:STEM] for word in WORD.findall(without_accents(text).lower())}
