"""Proves every published reading again against the texts here. It asks no model."""

from collections import Counter
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from pathlib import Path

import msgspec

from clima_peru.paper import Paper
from clima_peru.reading.files import best_text, fingerprint
from clima_peru.reading.finding import Reading
from clima_peru.reading.interpret import steps_of
from clima_peru.reading.proof import faults_of


# Studies handed to a process at once.
BATCH = 20


class _Proof(msgspec.Struct, frozen=True):
    """What the text of one study says of its reading."""

    text: str
    # What the text does not prove, and why.
    faults: list[tuple[str, str]]


def prove_readings(papers: Sequence[Paper], texts: Path, readings: Sequence[Reading]) -> int:
    """How many claims their study does not prove."""
    claiming = [each for each in readings if _claims(each)]
    by_id = {each.id: each for each in papers}
    selected = [each for each in claiming if each.study.id in by_id]

    with ProcessPoolExecutor() as pool:
        asked = ([by_id[each.study.id] for each in selected], selected, repeat(texts))
        proofs = pool.map(_prove, *asked, chunksize=BATCH)
        pairs = [(each, proof) for each, proof in zip(selected, proofs, strict=True) if proof]

    _report(claiming, pairs)
    return sum(len(proof.faults) for _, proof in pairs)


def _prove(paper: Paper, reading: Reading, texts: Path) -> _Proof | None:
    """What the text of the study says, or None when there is no text here."""
    text, _ = best_text(paper, texts)
    if not text:
        return None
    return _Proof(fingerprint(text), list(faults_of(reading, text)))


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

    changed = [reading.study.id for reading, proof in pairs if reading.text != proof.text]
    print(f"{len(changed):,} texts are not the ones that were read {' '.join(changed)}".rstrip())

    today = Counter(
        step.name
        for each in claiming
        for step in steps_of(each.source)
        if (made := each.made.get(step.name)) and made.rules == step.rules
    )
    for step in steps_of("full"):
        ran = today[step.name]
        print(f"{step.name}: {ran:,} with today's rules, {len(claiming) - ran:,} with others")
