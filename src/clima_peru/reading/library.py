"""Runs each step of a reading on every study that waits for it. Each job can be resumed."""

from collections.abc import Callable, Sequence
from itertools import batched
from pathlib import Path

from clima_peru.jobs import run_jobs
from clima_peru.paper import Paper
from clima_peru.reading.explain import is_repeated
from clima_peru.reading.files import best_text, load_readings, write_reading
from clima_peru.reading.finding import Change, Reading
from clima_peru.reading.interpret import (
    check_reading,
    describe_reading,
    explain_reading,
    interpret,
    judge_reading,
    keep_earlier,
    label_together,
)


# With more at once the model's account answers 429 and studies time out.
READERS = 12
# Studies in one question about labels, some twenty findings.
LABELLED_TOGETHER = 12


def read_papers(
    papers: Sequence[Paper], texts: Path, readings: Path, again: Sequence[str] = ()
) -> int:
    """Read each paper that has no reading from the best text there is, or only those `again`."""
    readings.mkdir(parents=True, exist_ok=True)
    earlier = _by_study(load_readings(readings))

    def is_waiting(paper: Paper) -> bool:
        if again and paper.id not in again:
            return False

        text, source = best_text(paper, texts)
        # A study read from its abstract is read again once its full text arrives.
        read_from = earlier[paper.id].source if paper.id in earlier else None
        return bool(text) and (bool(again) or read_from not in {source, "full"})

    def read(paper: Paper) -> str:
        text, source = best_text(paper, texts)
        reading = interpret(paper, text, source)
        if paper.id in earlier and not reading.findings:
            reading = keep_earlier(earlier[paper.id], reading, text)

        write_reading(readings, reading)
        return f"{len(reading.findings)} findings from the {source} text{_shown(reading.changes)}"

    waiting = [each for each in papers if is_waiting(each)]
    unread = set(again) - {each.id for each in waiting}
    for paper_id in sorted(unread):
        print(f"{paper_id} is not a selected study with a text here")
    return run_jobs(waiting, read, READERS, name=_id_of) + len(unread)


def judge_readings(papers: Sequence[Paper], texts: Path, readings: Path, before: str) -> int:
    """Judge again the findings last judged before a day, after the judge's rules change."""

    def outcome(old: Reading, new: Reading) -> str:
        return f"{len(new.findings)} of {len(old.findings)} findings stay"

    old = [each for each in load_readings(readings) if each.findings and each.date < before]
    return _run_step(old, papers, texts, readings, judge_reading, outcome)


def explain_readings(papers: Sequence[Paper], texts: Path, readings: Path) -> int:
    """Write again the explanations that only repeat their message."""

    def outcome(_old: Reading, new: Reading) -> str:
        return f"{sum(map(is_repeated, new.findings))} explanations still repeat the message"

    repeating = [each for each in load_readings(readings) if any(map(is_repeated, each.findings))]
    return _run_step(repeating, papers, texts, readings, explain_reading, outcome)


def check_readings(papers: Sequence[Paper], texts: Path, readings: Path) -> int:
    """Hold the explanations no model has checked yet against their study."""

    def outcome(old: Reading, new: Reading) -> str:
        return f"{len(new.changes) - len(old.changes)} explanations were wrong"

    unchecked = [each for each in load_readings(readings) if each.findings and not each.checker]
    return _run_step(unchecked, papers, texts, readings, check_reading, outcome)


def describe_readings(papers: Sequence[Paper], texts: Path, readings: Path) -> int:
    """Add the method and the recommendations to the readings with findings."""

    def outcome(_old: Reading, new: Reading) -> str:
        method = "a method" if new.method else "no method"
        return f"{method}, {len(new.recommendations)} recommendations"

    bare = [each for each in load_readings(readings) if each.findings and not each.describer]
    return _run_step(bare, papers, texts, readings, describe_reading, outcome)


def label_readings(readings: Path) -> int:
    """Mark which findings inform adaptation or mitigation, for the readings not yet marked."""
    waiting = [each for each in load_readings(readings) if each.findings and not each.labeller]
    batches = list(batched(waiting, LABELLED_TOGETHER, strict=False))

    def label(batch: Sequence[Reading]) -> str:
        labelled = label_together(batch)
        for each in labelled:
            write_reading(readings, each)

        marked = sum(bool(each.responses) for reading in labelled for each in reading.findings)
        return f"{marked} findings marked in {len(batch)} studies"

    return run_jobs(batches, label, READERS, name=lambda batch: batch[0].study.id)


def _run_step(
    waiting: Sequence[Reading],
    papers: Sequence[Paper],
    texts: Path,
    readings: Path,
    step: Callable[[Paper, str, Reading], Reading],
    outcome: Callable[[Reading, Reading], str],
) -> int:
    """Run one step on the readings whose text is here, and keep what it returns."""
    old = _by_study(waiting)
    here = [each for each in papers if each.id in old and best_text(each, texts)[0]]
    if len(here) < len(old):
        print(f"{len(old) - len(here)} studies have no text here and are left as they are")

    def run(paper: Paper) -> str:
        before = old[paper.id]
        after = step(paper, best_text(paper, texts)[0], before)
        write_reading(readings, after)
        return f"{outcome(before, after)}{_shown(after.changes[len(before.changes) :])}"

    return run_jobs(here, run, READERS, name=_id_of)


def _shown(changes: Sequence[Change]) -> str:
    return "".join(f"\n    {each.wrote}\n      {each.outcome}" for each in changes)


def _by_study(readings: Sequence[Reading]) -> dict[str, Reading]:
    return {each.study.id: each for each in readings}


def _id_of(paper: Paper) -> str:
    return paper.id
