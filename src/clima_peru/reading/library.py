"""Downloads every open paper once and reads every paper once. Both jobs can be resumed."""

from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from subprocess import TimeoutExpired

import httpx2
import msgspec

from clima_peru.openalex import fetch_open_copies
from clima_peru.paper import Paper
from clima_peru.reading.codex import ModelError
from clima_peru.reading.finding import Reading, Source
from clima_peru.reading.interpret import interpret
from clima_peru.reading.texts import fetch_text


DOWNLOADS = 16
READERS = 24
# An abstract shorter than this says what was studied, not what was found.
MIN_ABSTRACT = 500


def download_texts(papers: Sequence[Paper], texts: Path) -> None:
    """Keep each text in a file. An empty file marks a paper with no readable copy."""
    texts.mkdir(parents=True, exist_ok=True)
    missing = [each for each in papers if each.open_url and not _text_file(texts, each).exists()]
    copies = fetch_open_copies([each.id for each in missing])

    with httpx2.Client(timeout=httpx2.Timeout(30, connect=10)) as client:

        def download(paper: Paper) -> str:
            text = fetch_text(client, paper.title, copies.get(paper.id, [])) or ""
            _text_file(texts, paper).write_text(text)
            return f"{len(text):,} characters"

        _run_all(missing, download, DOWNLOADS)


def read_papers(papers: Sequence[Paper], texts: Path, readings: Path) -> None:
    """Write one reading for each paper that has none from the best text there is."""
    readings.mkdir(parents=True, exist_ok=True)

    def read(paper: Paper) -> str:
        text, source = _best_text(paper, texts)
        result = interpret(paper, text, source)
        write_reading(readings, result.reading)

        notes = "".join(f"\n    {message}\n      {reason}" for message, reason in result.notes)
        return f"{len(result.reading.findings)} findings from the {source} text{notes}"

    read_from = {each.study.id: each.source for each in load_readings(readings)}

    def is_waiting(paper: Paper) -> bool:
        text, source = _best_text(paper, texts)
        # A study read from its abstract is read again once its full text arrives.
        return bool(text) and read_from.get(paper.id) not in {source, "full"}

    _run_all([each for each in papers if is_waiting(each)], read, READERS)


def write_reading(readings: Path, reading: Reading) -> None:
    body = msgspec.json.format(msgspec.json.encode(reading), indent=2)
    _reading_file(readings, reading.study.id).write_bytes(body + b"\n")


def load_readings(readings: Path) -> list[Reading]:
    files = sorted(readings.glob("*.json"))
    return [msgspec.json.decode(each.read_bytes(), type=Reading) for each in files]


def _best_text(paper: Paper, texts: Path) -> tuple[str, Source]:
    file = _text_file(texts, paper)
    text = file.read_text() if file.exists() else ""
    if text:
        # A file may lack the abstract, which is where a study states its main results.
        return f"{paper.abstract}\n\n{text}", "full"

    return (paper.abstract if len(paper.abstract) >= MIN_ABSTRACT else ""), "abstract"


def _run_all(papers: Sequence[Paper], job: Callable[[Paper], str], workers: int) -> None:
    """Run the job on every paper. One that fails is reported and left for the next run."""
    with ThreadPoolExecutor(workers) as pool:
        running = {pool.submit(job, paper): paper for paper in papers}

        for done, future in enumerate(as_completed(running), start=1):
            paper = running[future]
            try:
                outcome = future.result()
            except (ModelError, OSError, TimeoutExpired, httpx2.HTTPError) as error:
                outcome = f"failed: {error}"
            print(f"[{done}/{len(papers)}] {paper.id} {outcome}", flush=True)


def _text_file(texts: Path, paper: Paper) -> Path:
    return texts / f"{paper.id}.txt"


def _reading_file(readings: Path, paper_id: str) -> Path:
    return readings / f"{paper_id}.json"
