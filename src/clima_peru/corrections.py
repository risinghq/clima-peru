"""Applies what a person corrected to what the models wrote.

A correction stays apart from the reading, so reading the study again does not undo it.
"""

from collections.abc import Mapping, Sequence
from pathlib import Path

import msgspec

from clima_peru.finding_record import records_of
from clima_peru.reading.finding import CheckedFinding, Reading


class Correction(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    """What to change in one finding. Its quote cannot change: it is the words of the study."""

    finding: str
    reason: str
    message: str | None = None
    explanation: str | None = None
    drop: bool = False


def load_corrections(file: Path) -> dict[str, Correction]:
    """The corrections, by the id of their finding."""
    found = msgspec.json.decode(file.read_bytes(), type=list[Correction])
    return {each.finding: each for each in found}


def corrected(readings: Sequence[Reading], corrections: Mapping[str, Correction]) -> list[Reading]:
    """The readings as they are published."""
    known = {record.id for each in readings for record in records_of(each)}
    for gone in corrections.keys() - known:
        print(f"{gone} has a correction and is no longer a finding")

    return [_correct(each, corrections) for each in readings]


def _correct(reading: Reading, corrections: Mapping[str, Correction]) -> Reading:
    findings: list[CheckedFinding] = []
    for record, finding in zip(records_of(reading), reading.findings, strict=True):
        correction = corrections.get(record.id)
        if correction is None:
            findings.append(finding)
        elif not correction.drop:
            findings.append(
                msgspec.structs.replace(
                    finding,
                    message=correction.message or finding.message,
                    explanation=correction.explanation or finding.explanation,
                )
            )

    return msgspec.structs.replace(reading, findings=findings)
