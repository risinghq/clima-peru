"""Proves every published reading again against the texts here. It asks no model."""

from collections import Counter
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from pathlib import Path

import msgspec

from clima_peru.paper import Paper
from clima_peru.reading.excerpts import MAX_CHARACTERS
from clima_peru.reading.files import best_text, fingerprint, load_readings, write_reading
from clima_peru.reading.finding import Reading
from clima_peru.reading.interpret import RULES
from clima_peru.reading.proof import faults_of


# Studies handed to a process at once.
BATCH = 20


class _Proof(msgspec.Struct, frozen=True):
    """What the text of one study says of its reading."""

    text: str
    characters: int
    # What the text does not prove, and why.
    faults: list[tuple[str, str]]


def prove_readings(papers: Sequence[Paper], texts: Path, readings: Path, *, record: bool) -> int:
    """How many claims their study does not prove. `record` notes the text that proved the rest."""
    claiming = [each for each in load_readings(readings) if _claims(each)]
    by_id = {each.id: each for each in papers}
    selected = [each for each in claiming if each.study.id in by_id]

    with ProcessPoolExecutor() as pool:
        asked = ([by_id[each.study.id] for each in selected], selected, repeat(texts))
        proofs = pool.map(_prove, *asked, chunksize=BATCH)
        pairs = [(each, proof) for each, proof in zip(selected, proofs, strict=True) if proof]

    if record:
        for reading, proof in pairs:
            if not proof.faults and reading.text != proof.text:
                write_reading(readings, msgspec.structs.replace(reading, text=proof.text))

    _report(claiming, pairs)
    return sum(len(proof.faults) for _, proof in pairs)


def _prove(paper: Paper, reading: Reading, texts: Path) -> _Proof | None:
    """What the text of the study says, or None when there is no text here."""
    text, _ = best_text(paper, texts)
    if not text:
        return None
    return _Proof(fingerprint(text), len(text), list(faults_of(reading, text)))


def _claims(reading: Reading) -> int:
    """How many things the reading says that a quote must prove."""
    return len(reading.findings) + bool(reading.method) + len(reading.recommendations)


def _report(claiming: Sequence[Reading], pairs: Sequence[tuple[Reading, _Proof]]) -> None:
    for reading, proof in pairs:
        for wrote, reason in proof.faults:
            print(f"{reading.study.id} {reason}\n    {wrote}")

    claims = sum(_claims(reading) for reading, _ in pairs)
    faults = sum(len(proof.faults) for _, proof in pairs)
    print(f"{claims - faults:,} of {claims:,} claims hold in {len(pairs):,} studies")

    absent = len(claiming) - len(pairs)
    print(f"{absent:,} studies with claims have no text here")

    changed = [
        reading.study.id for reading, proof in pairs if reading.text not in {None, proof.text}
    ]
    print(f"{len(changed):,} texts changed since they were recorded {' '.join(changed)}".rstrip())
    unrecorded = sum(reading.text is None for reading, _ in pairs)
    print(f"{unrecorded:,} readings do not say which text they come from")

    long = sum(proof.characters > MAX_CHARACTERS for _, proof in pairs)
    print(f"{long:,} studies are too long, so a model read only their opening and their end")

    for step, count in _by_rules(claiming).items():
        print(f"{step}: {count}")


def _by_rules(readings: Sequence[Reading]) -> dict[str, str]:
    """For each step, how many readings ran with today's rules."""
    counts: dict[str, str] = {}
    for step, now in RULES.items():
        ran_with = Counter(each.rules.get(step) for each in readings)
        today, unrecorded = ran_with[now], ran_with[None]
        other = len(readings) - today - unrecorded
        counts[step] = f"{today:,} with today's rules, {other:,} with others, {unrecorded:,} unsaid"
    return counts
