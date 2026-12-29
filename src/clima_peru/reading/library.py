"""Brings the readings of many studies up to date. A run that stops can be started again."""

from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from clima_peru.jobs import run_jobs
from clima_peru.paper import Paper
from clima_peru.reading.files import best_text, load_readings, write_reading
from clima_peru.reading.finding import Reading
from clima_peru.reading.interpret import bring_up_to_date, steps_due
from clima_peru.reading.memory import Memory


# The model's account takes this many at once without refusing any.
READERS = 20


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

    def read(paper: Paper) -> str:
        text, source = best_text(paper, texts)
        before = earlier.get(paper.id)
        after = bring_up_to_date(memory, paper, text, source, before)
        write_reading(readings, after)
        return _outcome(before, after)

    return run_jobs(waiting, read, READERS, name=lambda paper: paper.id)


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
    return steps_due(earlier, text)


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
