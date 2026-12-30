"""Brings the readings of many studies up to date. A run that stops can be started again."""

import hashlib

from collections import Counter
from collections.abc import Mapping, Sequence
from itertools import batched
from pathlib import Path

from clima_peru.jobs import run_jobs
from clima_peru.paper import Paper
from clima_peru.reading.files import best_text, load_readings, write_reading
from clima_peru.reading.finding import Finding, Reading
from clima_peru.reading.interpret import (
    INTERPRET,
    bring_up_to_date,
    propose_from_abstracts,
    steps_due,
)
from clima_peru.reading.memory import Memory


# The account answers about 19 questions a minute for the reader's model. More at once only wait.
READERS = 24
# Ten at once were read as well as one by one, in a tenth of the questions.
ABSTRACTS_TOGETHER = 10


def read_studies(
    papers: Sequence[Paper],
    texts: Path,
    readings: Path,
    memory: Memory,
    only: Sequence[str] = (),
    limit: int | None = None,
    *,
    dry_run: bool = False,
) -> int:
    """Run the steps each study lacks, or say which with `dry_run`. Return how many failed."""
    readings.mkdir(parents=True, exist_ok=True)
    earlier = {each.study.id: each for each in load_readings(readings)}
    chosen = _chosen(papers, only)

    due = {each.id: _due(each, texts, earlier.get(each.id)) for each in chosen}
    # The ones never read go first: they add to the site, and the others only improve it.
    waiting = sorted(
        (each for each in chosen if due[each.id]), key=lambda paper: paper.id in earlier
    )[:limit]
    _report(waiting, due, len(chosen))
    if dry_run:
        return 0
    return read_each(memory, waiting, texts, earlier, readings)


def read_each(
    memory: Memory,
    papers: Sequence[Paper],
    texts: Path,
    earlier: Mapping[str, Reading],
    readings: Path,
) -> int:
    """Write the reading of each study, up to date. Return how many failed."""
    together = [each for each in papers if _is_read_with_others(each, texts, earlier)]
    proposed = _read_abstracts(memory, together)
    unread = {each.id for each in together} - proposed.keys()

    def read(paper: Paper) -> str:
        text, source = best_text(paper, texts)
        before = earlier.get(paper.id)
        after = bring_up_to_date(memory, paper, text, source, before, proposed.get(paper.id))
        write_reading(readings, after)
        return _outcome(before, after)

    ready = [each for each in papers if each.id not in unread]
    return len(unread) + run_jobs(ready, read, READERS, name=lambda paper: paper.id)


def _is_read_with_others(paper: Paper, texts: Path, earlier: Mapping[str, Reading]) -> bool:
    text, source = best_text(paper, texts)
    due = steps_due(earlier.get(paper.id), text, source)
    return source == "abstract" and INTERPRET.name in due


def _read_abstracts(memory: Memory, papers: Sequence[Paper]) -> dict[str, list[Finding]]:
    """What the reader finds in each abstract. Those of a question that failed are missing."""
    # A model compares what it reads at once, so no batch is of one kind, such as one journal.
    mixed = sorted(papers, key=lambda paper: hashlib.sha256(paper.id.encode()).digest())
    proposed: dict[str, list[Finding]] = {}

    def read(batch: Sequence[Paper]) -> str:
        found = propose_from_abstracts(memory, batch)
        proposed.update(zip((each.id for each in batch), found, strict=True))
        return f"{sum(map(len, found))} findings proposed from {len(batch)} abstracts"

    batches = list(batched(mixed, ABSTRACTS_TOGETHER, strict=False))
    run_jobs(batches, read, READERS, name=lambda batch: f"abstracts from {batch[0].id}")
    return proposed


def _chosen(papers: Sequence[Paper], only: Sequence[str]) -> list[Paper]:
    """The papers named, in the order they were named, or all of them."""
    if not only:
        return list(papers)

    by_id = {each.id: each for each in papers}
    for unknown in (each for each in only if each not in by_id):
        print(f"{unknown} is not a selected study")
    return [by_id[each] for each in only if each in by_id]


def _due(paper: Paper, texts: Path, earlier: Reading | None) -> list[str]:
    text, source = best_text(paper, texts)
    # What was read from a full text is not read again from less, when that text is not here.
    if not text or (earlier and earlier.source == "full" and source == "abstract"):
        return []
    return steps_due(earlier, text, source)


def _report(waiting: Sequence[Paper], due: dict[str, list[str]], chosen: int) -> None:
    print(f"{len(waiting):,} of {chosen:,} studies to bring up to date", flush=True)
    for first, count in Counter(due[each.id][0] for each in waiting).items():
        print(f"  {count:,} from the step «{first}»", flush=True)


def _outcome(before: Reading | None, after: Reading) -> str:
    earlier = {each.quote for each in before.findings} if before else set[str]()
    stay = sum(each.quote in earlier for each in after.findings)
    return (
        f"{len(after.findings)} findings from the {after.source} text,"
        f" {stay} of the {len(earlier)} there were"
    )
