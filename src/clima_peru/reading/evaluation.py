"""Measures how often the readings are right, from a sample that was judged apart.

The same readings give the same sample, and the same labels give the same rates.
"""

import hashlib

from collections import Counter
from collections.abc import Callable, Sequence
from math import sqrt
from pathlib import Path
from typing import Literal

import msgspec

from clima_peru.finding_record import records_of
from clima_peru.jobs import run_jobs
from clima_peru.paper import Paper
from clima_peru.reading.excerpts import passage_of
from clima_peru.reading.files import best_text, fingerprint, load_readings, write_reading
from clima_peru.reading.finding import CheckedFinding, Reading
from clima_peru.reading.interpret import interpret
from clima_peru.reading.library import READERS
from clima_peru.reading.proof import MIN_QUOTE, letters_of


# How many are drawn for each source and reader.
FINDINGS_EACH = 15
SILENT_EACH = 10
REPEATED_EACH = 10

# What may be wrong with a finding. `quote` does not hold the whole message, though the study does.
# `choice` is a true sentence that is not a result of the study.
Fault = Literal["message", "explanation", "quote", "figure", "place", "choice"]
# The source and the reader of a study, whose errors differ.
Group = tuple[str, str]


class FindingLabel(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    id: str
    # The fingerprint of the words that were judged.
    words: str
    faults: list[Fault]
    note: str = ""


class SilentLabel(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    """A study without findings, and whether it had one to tell."""

    id: str
    missed: bool
    note: str = ""


class Labels(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    labeller: str
    date: str
    findings: list[FindingLabel]
    silent: list[SilentLabel]


class Rate(msgspec.Struct, frozen=True):
    """A share of all the readings, estimated from a sample, with its 95 % interval."""

    share: float
    low: float
    high: float
    sampled: int

    def __str__(self) -> str:
        return f"{self.share:.0%} ({self.low:.0%} to {self.high:.0%}, from {self.sampled})"


class _Shown(msgspec.Struct, frozen=True):
    """A published finding with what groups it."""

    id: str
    group: Group
    finding: CheckedFinding
    study: str


def write_sheet(papers: Sequence[Paper], texts: Path, readings: Path, sheet: Path) -> None:
    """Write what a person or a model must judge, each with the part of the study that decides."""
    loaded = load_readings(readings)
    by_id = {each.id: each for each in papers}
    parts: list[str] = []

    for each in _drawn(_findings_of(loaded), FINDINGS_EACH, _finding_key):
        if paper := by_id.get(each.study):
            text, source = best_text(paper, texts)
            found = each.finding
            figure = f"{found.figure.value}, {found.figure.meaning}" if found.figure else "none"
            parts.append(
                f"## {each.id} {words_of(found)}\n{paper.title} ({paper.year}, {source})\n"
                f"message: {found.message}\nexplanation: {found.explanation}\nfigure: {figure}\n"
                f"kind: {found.kind}. place: {found.place}, {found.regions}, {found.zones}\n"
                f"quote: {found.quote}\npassage: {passage_of(text, found.quote)}\n"
            )

    silent = [each for each in loaded if not each.findings]
    for each in _drawn(silent, SILENT_EACH, _study_key):
        if paper := by_id.get(each.study.id):
            shown = paper.abstract or best_text(paper, texts)[0][:3_000]
            parts.append(f"## {paper.id} silent\n{paper.title} ({paper.year})\n{shown}\n")

    sheet.write_text("\n".join(parts))
    print(f"{len(parts)} to judge in {sheet}")


def read_sample_again(papers: Sequence[Paper], texts: Path, readings: Path, repeats: Path) -> int:
    """Read a sample of the studies a second time, beside the readings that are published."""
    repeats.mkdir(parents=True, exist_ok=True)
    loaded = load_readings(readings)
    silent = [each for each in loaded if not each.findings]
    speaking = [each for each in loaded if each.findings]
    drawn = {
        each.study.id
        for part in (silent, speaking)
        for each in _drawn(part, REPEATED_EACH, _study_key)
    } - {each.study.id for each in load_readings(repeats)}

    def read(paper: Paper) -> str:
        text, source = best_text(paper, texts)
        reading = interpret(paper, text, source)
        write_reading(repeats, reading)
        return f"{len(reading.findings)} findings"

    waiting = [each for each in papers if each.id in drawn and best_text(each, texts)[0]]
    return run_jobs(waiting, read, READERS, name=lambda paper: paper.id)


def evaluate(readings: Path, folder: Path) -> list[tuple[str, Rate]]:
    """What the labels and the second readings say of everything published."""
    loaded = load_readings(readings)
    return [
        *_label_rates(loaded, _load_labels(folder)),
        *_repeat_rates(loaded, load_readings(folder / "repeat")),
    ]


def changed_since_judged(readings: Path, folder: Path) -> int:
    """How many judged findings say something else today, or are gone."""
    now = {each.id: words_of(each.finding) for each in _findings_of(load_readings(readings))}
    return sum(now.get(each.id) != each.words for each in _load_labels(folder).findings)


def _load_labels(folder: Path) -> Labels:
    return msgspec.json.decode((folder / "labels.json").read_bytes(), type=Labels)


def words_of(finding: CheckedFinding) -> str:
    figure = finding.figure.value if finding.figure else ""
    return fingerprint("\n".join((finding.message, finding.explanation, figure, finding.quote)))


def _label_rates(readings: Sequence[Reading], labels: Labels) -> list[tuple[str, Rate]]:
    shown = _findings_of(readings)
    faults = {each.id: each.faults for each in labels.findings}
    # A corrected finding keeps its verdict: mending the sample must not raise the rate of the rest.
    judged = [(each, faults[each.id]) for each in shown if each.id in faults]
    sizes = Counter(each.group for each in shown)

    silent = {each.study.id: _group(each) for each in readings if not each.findings}
    missed = [(silent[each.id], each.missed) for each in labels.silent if each.id in silent]

    return [
        ("findings with no fault", _rate([(e.group, not wrong) for e, wrong in judged], sizes)),
        (
            "findings whose message and figure are right",
            _rate(
                [(e.group, not {"message", "figure"} & set(wrong)) for e, wrong in judged], sizes
            ),
        ),
        ("studies without findings that had one", _rate(missed, Counter(silent.values()))),
    ]


def _repeat_rates(
    readings: Sequence[Reading], repeats: Sequence[Reading]
) -> list[tuple[str, Rate]]:
    again = {each.study.id: each for each in repeats}
    pairs = [(each, again[each.study.id]) for each in readings if each.study.id in again]

    # Studies with and without findings were drawn apart, so they are weighed apart.
    drawn = [
        ((*_group(old), bool(old.findings)), bool(old.findings) == bool(new.findings))
        for old, new in pairs
    ]
    studies = Counter((*_group(each), bool(each.findings)) for each in readings)

    found = [
        (_group(old), any(_same_place(each, other) for other in new.findings))
        for old, new in pairs
        for each in old.findings
    ]
    findings = Counter(each.group for each in _findings_of(readings))
    return [
        (
            "studies where a second reading agrees on whether there is a finding",
            _rate(drawn, studies),
        ),
        ("findings that a second reading takes from the same sentence", _rate(found, findings)),
    ]


def _rate[Key](outcomes: Sequence[tuple[Key, bool]], sizes: Counter[Key]) -> Rate:
    """The share of true outcomes, with each group counted by its size and not by its sample."""
    if not outcomes:
        return Rate(0, 0, 1, 0)

    sampled = Counter(group for group, _ in outcomes)
    held = Counter(group for group, outcome in outcomes if outcome)
    total = sum(sizes[group] for group in sampled)
    weights = {group: sizes[group] / total for group in sampled}

    share = sum(weight * held[group] / sampled[group] for group, weight in weights.items())
    # Unequal weights leave a sample worth fewer than it has.
    worth = 1 / sum(weight**2 / sampled[group] for group, weight in weights.items())
    low, high = _wilson(share, worth)
    return Rate(share, low, high, len(outcomes))


def _wilson(share: float, count: float) -> tuple[float, float]:
    """The interval of Wilson, which still holds near 0 and 1."""
    z = 1.96
    middle = share + z**2 / (2 * count)
    spread = z * sqrt(share * (1 - share) / count + z**2 / (4 * count**2))
    scale = 1 + z**2 / count
    return max(0.0, (middle - spread) / scale), min(1.0, (middle + spread) / scale)


def _same_place(finding: CheckedFinding, other: CheckedFinding) -> bool:
    quote, second = letters_of(finding.quote), letters_of(other.quote)
    starts = range(max(1, len(quote) - MIN_QUOTE + 1))
    return any(quote[start : start + MIN_QUOTE] in second for start in starts)


def _findings_of(readings: Sequence[Reading]) -> list[_Shown]:
    return [
        _Shown(record.id, _group(reading), finding, reading.study.id)
        for reading in readings
        for record, finding in zip(records_of(reading), reading.findings, strict=True)
    ]


def _group(reading: Reading) -> Group:
    return reading.source, reading.reader


def _finding_key(shown: _Shown) -> tuple[str, Group]:
    return shown.id, shown.group


def _study_key(reading: Reading) -> tuple[str, Group]:
    return reading.study.id, _group(reading)


def _drawn[Item](
    items: Sequence[Item], each: int, key: Callable[[Item], tuple[str, Group]]
) -> list[Item]:
    """The first of each group in an order that no one chose and that never changes."""
    taken: Counter[Group] = Counter()
    drawn: list[Item] = []
    for item in sorted(items, key=lambda item: hashlib.sha256(key(item)[0].encode()).digest()):
        group = key(item)[1]
        if taken[group] < each:
            taken[group] += 1
            drawn.append(item)
    return drawn
