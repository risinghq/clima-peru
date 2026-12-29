"""Asks a model which findings are about adapting to climate change or causing less of it."""

from collections.abc import Sequence

import msgspec

from clima_peru.reading import instructions
from clima_peru.reading.codex import MODEL, ModelError, Step
from clima_peru.reading.finding import CheckedFinding, Response


class _Label(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    number: int
    responses: list[Response]


class _Answer(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    labels: list[_Label]


LABEL = Step(MODEL, "medium", instructions.LABEL, _Answer)


def label(findings: Sequence[CheckedFinding]) -> list[CheckedFinding]:
    """The same findings, each with the responses that two answers agree it informs."""
    first = _responses(findings)
    marked = [number for number, responses in enumerate(first) if responses]
    # A mark in a long list at times lands on the wrong finding. The shorter list shows it.
    second = _responses([findings[number] for number in marked]) if marked else []

    agreed = {number: first[number] & again for number, again in zip(marked, second, strict=True)}
    return [
        msgspec.structs.replace(finding, responses=sorted(agreed.get(number, ())))
        for number, finding in enumerate(findings)
    ]


def _responses(findings: Sequence[CheckedFinding]) -> list[set[Response]]:
    listed = "\n".join(
        f"{number}. {each.message} {each.explanation}"
        for number, each in enumerate(findings, start=1)
    )
    labels = LABEL.ask(listed).labels

    if [each.number for each in labels] != list(range(1, len(findings) + 1)):
        message = f"{len(labels)} labels for {len(findings)} findings, or out of order"
        raise ModelError(message)

    return [set(each.responses) for each in labels]
