"""Asks a model which findings are about adapting to climate change or causing less of it."""

from collections.abc import Sequence

import msgspec

from clima_peru.reading import instructions, models
from clima_peru.reading.codex import ModelError
from clima_peru.reading.finding import CheckedFinding, Response
from clima_peru.reading.memory import Memory, Step


class _Label(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    number: int
    responses: list[Response]


class _Labels(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    labels: list[_Label]


LABEL = Step("label", models.READER, "medium", instructions.LABEL, _Labels)


def label(memory: Memory, findings: Sequence[CheckedFinding]) -> list[CheckedFinding]:
    """The same findings, each with the responses to climate change that it informs."""
    listed = "\n".join(
        f"{number}. {each.message} {each.explanation}"
        for number, each in enumerate(findings, start=1)
    )
    labels = memory.ask(LABEL, listed).labels
    if [each.number for each in labels] != list(range(1, len(findings) + 1)):
        message = f"{len(labels)} labels for {len(findings)} findings, or out of order"
        raise ModelError(message)

    return [
        msgspec.structs.replace(finding, responses=sorted(set(each.responses)))
        for finding, each in zip(findings, labels, strict=True)
    ]
