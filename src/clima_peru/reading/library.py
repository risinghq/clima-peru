"""Downloads every open paper once and reads every paper once. Both jobs can be resumed."""

from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from itertools import batched
from pathlib import Path
from subprocess import TimeoutExpired

import httpx2
import msgspec

from clima_peru.lareferencia import is_repository_id
from clima_peru.openalex import fetch_open_copies
from clima_peru.paper import Paper
from clima_peru.reading.codex import ModelError
from clima_peru.reading.explain import is_repeated
from clima_peru.reading.finding import Reading, Source
from clima_peru.reading.interpret import (
    Interpretation,
    check_reading,
    describe_reading,
    explain_repeated,
    interpret,
    judge_again,
    label_together,
)
from clima_peru.reading.texts import fetch_text, open_client, read_pdf


DOWNLOADS = 16
# With more at once the model's account answers 429 and studies time out.
READERS = 12
# Studies in one question about labels, some twenty findings.
LABELLED_TOGETHER = 12
# An abstract shorter than this says what was studied, not what was found.
MIN_ABSTRACT = 500


def download_texts(papers: Sequence[Paper], texts: Path) -> None:
    """Keep each text in a file. An empty file marks a paper with no readable copy."""
    texts.mkdir(parents=True, exist_ok=True)
    is_open = [each for each in papers if each.open_url or each.copies]
    missing = [each for each in is_open if not _text_file(texts, each).exists()]
    in_openalex = [each.id for each in missing if not is_repository_id(each.id)]
    copies = fetch_open_copies(in_openalex)

    with open_client() as client:

        def download(paper: Paper) -> str:
            addresses = [*copies.get(paper.id, []), *paper.copies]
            text = fetch_text(client, paper.title, addresses) or ""
            _text_file(texts, paper).write_text(text)
            return f"{len(text):,} characters"

        _run_all(missing, download, DOWNLOADS)


def import_pdfs(papers: Sequence[Paper], pdfs: Path, texts: Path) -> None:
    """Keep the text of each PDF that a person saved as `<study id>.pdf`."""
    texts.mkdir(parents=True, exist_ok=True)
    saved = [each for each in papers if _pdf_file(pdfs, each).exists()]

    def convert(paper: Paper) -> str:
        text = read_pdf(_pdf_file(pdfs, paper).read_bytes(), paper.title)
        if text is None:
            return "not readable as this study"

        _text_file(texts, paper).write_text(text)
        return f"{len(text):,} characters"

    _run_all(saved, convert, workers=1)


def read_papers(papers: Sequence[Paper], texts: Path, readings: Path) -> None:
    """Write one reading for each paper that has none from the best text there is."""
    readings.mkdir(parents=True, exist_ok=True)

    def read(paper: Paper) -> str:
        text, source = _best_text(paper, texts)
        result = interpret(paper, text, source)
        reading = result.reading
        if paper.id in earlier and not reading.findings:
            # Its findings passed every check. A new try with other quotes does not refute them.
            kept = earlier[paper.id]
            reading = msgspec.structs.replace(reading, findings=kept.findings, checker=kept.checker)

        write_reading(readings, reading)
        return f"{len(reading.findings)} findings from the {source} text{_notes(result)}"

    earlier = {each.study.id: each for each in load_readings(readings)}

    def is_waiting(paper: Paper) -> bool:
        text, source = _best_text(paper, texts)
        # A study read from its abstract is read again once its full text arrives.
        read_from = earlier[paper.id].source if paper.id in earlier else None
        return bool(text) and read_from not in {source, "full"}

    _run_all([each for each in papers if is_waiting(each)], read, READERS)


def judge_readings(papers: Sequence[Paper], texts: Path, readings: Path, before: str) -> None:
    """Judge again the findings last judged before a day, after the judge's rules change."""
    old = {
        each.study.id: each
        for each in load_readings(readings)
        if each.findings and each.date < before
    }
    waiting = [each for each in papers if each.id in old and _best_text(each, texts)[0]]
    print(f"{len(old) - len(waiting)} studies have no text here to judge against")

    def judge(paper: Paper) -> str:
        reading = old[paper.id]
        result = judge_again(paper, _best_text(paper, texts)[0], reading)
        write_reading(readings, result.reading)

        kept = len(result.reading.findings)
        return f"{kept} of {len(reading.findings)} findings stay{_notes(result)}"

    _run_all(waiting, judge, READERS)


def explain_readings(papers: Sequence[Paper], texts: Path, readings: Path) -> None:
    """Write again the explanations that only repeat their message."""
    repeating = {
        each.study.id: each
        for each in load_readings(readings)
        if any(map(is_repeated, each.findings))
    }
    waiting = [each for each in papers if each.id in repeating and _best_text(each, texts)[0]]

    def explain(paper: Paper) -> str:
        reading = repeating[paper.id]
        explained = explain_repeated(paper, _best_text(paper, texts)[0], reading)
        write_reading(readings, explained)

        left = sum(map(is_repeated, explained.findings))
        return f"{left} explanations still repeat the message"

    _run_all(waiting, explain, READERS)


def check_readings(papers: Sequence[Paper], texts: Path, readings: Path) -> None:
    """Hold the explanations no model has checked yet against their study."""
    unchecked = {
        each.study.id: each
        for each in load_readings(readings)
        if each.findings and each.checker is None
    }
    waiting = [each for each in papers if each.id in unchecked and _best_text(each, texts)[0]]
    print(f"{len(unchecked) - len(waiting)} studies have no text here to check against")

    def check(paper: Paper) -> str:
        result = check_reading(paper, _best_text(paper, texts)[0], unchecked[paper.id])
        write_reading(readings, result.reading)
        return f"{len(result.notes)} explanations were wrong{_notes(result)}"

    _run_all(waiting, check, READERS)


def describe_readings(papers: Sequence[Paper], texts: Path, readings: Path) -> None:
    """Add the method and the recommendations to the readings with findings."""
    bare = {
        each.study.id: each
        for each in load_readings(readings)
        if each.findings and each.describer is None
    }
    waiting = [each for each in papers if each.id in bare and _best_text(each, texts)[0]]
    print(f"{len(bare) - len(waiting)} studies have no text here to describe")

    def describe(paper: Paper) -> str:
        result = describe_reading(paper, _best_text(paper, texts)[0], bare[paper.id])
        write_reading(readings, result.reading)

        method = "a method" if result.reading.method else "no method"
        return f"{method}, {len(result.reading.recommendations)} recommendations{_notes(result)}"

    _run_all(waiting, describe, READERS)


def label_readings(readings: Path) -> None:
    """Mark which findings inform adaptation or mitigation, for the readings not yet marked."""
    waiting = [each for each in load_readings(readings) if each.findings and each.labeller is None]
    batches = list(batched(waiting, LABELLED_TOGETHER, strict=False))

    def label(batch: Sequence[Reading]) -> str:
        labelled = label_together(batch)
        for each in labelled:
            write_reading(readings, each)

        marked = sum(bool(each.responses) for reading in labelled for each in reading.findings)
        return f"{marked} findings marked in {len(batch)} studies"

    _run_named(batches, label, READERS, name=lambda batch: batch[0].study.id)


def _notes(result: Interpretation) -> str:
    return "".join(f"\n    {message}\n      {reason}" for message, reason in result.notes)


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
    _run_named(papers, job, workers, name=lambda paper: paper.id)


def _run_named[Item](
    items: Sequence[Item], job: Callable[[Item], str], workers: int, name: Callable[[Item], str]
) -> None:
    """Run the job on every item. One that fails is reported and left for the next run."""
    with ThreadPoolExecutor(workers) as pool:
        running = {pool.submit(job, item): name(item) for item in items}

        for done, future in enumerate(as_completed(running), start=1):
            try:
                outcome = future.result()
            except (ModelError, OSError, TimeoutExpired, httpx2.HTTPError) as error:
                outcome = f"failed: {error}"
            print(f"[{done}/{len(items)}] {running[future]} {outcome}", flush=True)


def _pdf_file(pdfs: Path, paper: Paper) -> Path:
    return pdfs / f"{paper.id}.pdf"


def _text_file(texts: Path, paper: Paper) -> Path:
    return texts / f"{paper.id}.txt"


def _reading_file(readings: Path, paper_id: str) -> Path:
    return readings / f"{paper_id}.json"
