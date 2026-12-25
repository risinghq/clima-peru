"""A finding as it is published: with its id and the study it comes from."""

import hashlib

from collections import Counter

import msgspec

from clima_peru.reading.finding import CheckedFinding, Reading


class FindingRecord(msgspec.Struct, frozen=True):
    """A finding ready to serve, addressed by its own id."""

    id: str
    study_id: str
    finding: CheckedFinding


def records_of(reading: Reading) -> list[FindingRecord]:
    """The findings of a reading. The id comes from the quote, so a corrected text keeps it."""
    seen: Counter[str] = Counter()
    records: list[FindingRecord] = []

    for finding in reading.findings:
        key = hashlib.sha256(finding.quote.encode()).hexdigest()[:4]
        seen[key] += 1
        repeat = f"-{seen[key]}" if seen[key] > 1 else ""
        records.append(
            FindingRecord(f"{reading.study.id}-{key}{repeat}", reading.study.id, finding)
        )

    return records
