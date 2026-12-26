"""A finding as it is published: with its id, its study and the units people use."""

import hashlib

from collections import Counter

import msgspec

from clima_peru.reading.finding import CheckedFinding, Reading
from clima_peru.units import in_plain_units


class FindingRecord(msgspec.Struct, frozen=True):
    """A finding ready to serve, addressed by its own id."""

    id: str
    study_id: str
    year: int
    # The kind of publication, as the study names it.
    publication: str
    finding: CheckedFinding


def records_of(reading: Reading) -> list[FindingRecord]:
    """The findings of a reading. The id comes from the quote, so a corrected text keeps it."""
    study = reading.study
    seen: Counter[str] = Counter()
    records: list[FindingRecord] = []

    for finding in reading.findings:
        key = hashlib.sha256(finding.quote.encode()).hexdigest()[:4]
        seen[key] += 1
        repeat = f"-{seen[key]}" if seen[key] > 1 else ""
        finding_id = f"{study.id}-{key}{repeat}"
        records.append(
            FindingRecord(finding_id, study.id, study.year, study.kind, _in_plain_units(finding))
        )

    return records


def _in_plain_units(finding: CheckedFinding) -> CheckedFinding:
    figure = finding.figure
    if figure:
        figure = msgspec.structs.replace(figure, value=in_plain_units(figure.value))

    return msgspec.structs.replace(
        finding,
        message=in_plain_units(finding.message),
        explanation=in_plain_units(finding.explanation),
        figure=figure,
    )
