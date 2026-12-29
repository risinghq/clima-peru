"""A model asked apart from the reader holds each explanation against the whole study.

The judge sees only the passage of the quote, and the proof only knows whether a number is there.
"""

from typing import Annotated

import msgspec

from clima_peru.paper import Paper
from clima_peru.reading.codex import ask
from clima_peru.reading.excerpts import fitted, passage_of
from clima_peru.reading.finding import CheckedFinding
from clima_peru.reading.instructions import CHECK


EFFORT = "low"


class Correction(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    errors: Annotated[list[str], msgspec.Meta(description="Empty when the study says it all")]
    explanation: Annotated[str, msgspec.Meta(description="Identical when there are no errors")]


def check(paper: Paper, text: str, finding: CheckedFinding, model: str) -> Correction:
    question = (
        f"Título: {paper.title}\nAño: {paper.year}\n\n"
        f"message: {finding.message}\nexplanation: {finding.explanation}\nquote: {finding.quote}\n\n"
        f"Pasaje de la cita: {passage_of(text, finding.quote)}\n\n"
        f"Estudio: {fitted(text)}"
    )
    return ask(model, EFFORT, CHECK, question, Correction)
