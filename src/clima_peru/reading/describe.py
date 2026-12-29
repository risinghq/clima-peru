"""Asks a model how a study was made, what it advises, and what its findings help people do."""

import re

from collections.abc import Sequence
from typing import Annotated

import msgspec

from clima_peru.finding_record import LINE_HYPHEN
from clima_peru.paper import Paper
from clima_peru.reading.codex import ask
from clima_peru.reading.excerpts import fitted
from clima_peru.reading.finding import CheckedFinding, Passage, Response
from clima_peru.reading.instructions import DESCRIBE


EFFORT = "low"
CUT_WORD = re.compile(r"(?<=[^\W\d_])-\s*\n\s*(?=[^\W\d_])")


class Description(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    method: Passage | None
    recommendations: list[Passage]
    responses: Annotated[
        list[list[Response]], msgspec.Meta(description="One list for each finding, in order")
    ]


def describe(
    paper: Paper, text: str, findings: Sequence[CheckedFinding], model: str
) -> Description:
    listed = "\n".join(
        f"{number}. {each.message} {each.explanation}"
        for number, each in enumerate(findings, start=1)
    )
    question = f"Título: {paper.title}\nAño: {paper.year}\n\nHallazgos:\n{listed}\n\nEstudio: {fitted(text)}"
    answer = ask(model, EFFORT, DESCRIBE, question, Description)
    return msgspec.structs.replace(
        answer,
        method=_in_one_line(answer.method) if answer.method else None,
        recommendations=[_in_one_line(each) for each in answer.recommendations],
    )


def _in_one_line(passage: Passage) -> Passage:
    """The passage with the lines of its PDF joined, and the words they cut."""
    whole = CUT_WORD.sub("", passage.quote.replace(LINE_HYPHEN, "-"))
    return msgspec.structs.replace(passage, quote=" ".join(whole.split()))
