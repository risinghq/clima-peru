"""Gets the full text of each open paper once, from the web or from PDFs a person saved."""

from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from clima_peru.jobs import run_jobs
from clima_peru.paper import Paper
from clima_peru.reading.files import has_text, keep_failure, keep_text, was_tried
from clima_peru.reading.texts import fetch_text, open_client, read_pdf


DOWNLOADS = 16


def download_texts(papers: Sequence[Paper], texts: Path, *, again: bool) -> int:
    """Keep each text, or why there is none. `again` also tries the ones that had none."""
    texts.mkdir(parents=True, exist_ok=True)
    is_done = has_text if again else was_tried
    missing = [each for each in papers if each.copies and not is_done(texts, each.id)]
    # The site of each problem is in its file. Here only the kinds are counted.
    problems: Counter[str] = Counter()

    with open_client() as client:

        def download(paper: Paper) -> str:
            text, problem = fetch_text(client, paper.title, paper.copies)
            if text is None:
                keep_failure(texts, paper.id, problem)
                problems[problem.split(":")[0]] += 1
                return problem

            keep_text(texts, paper.id, text)
            return f"{len(text):,} characters"

        failed = run_jobs(missing, download, DOWNLOADS, name=_id_of)

    for problem, times in problems.most_common():
        print(f"{times:,} without a text: {problem}")
    return failed


def import_pdfs(papers: Sequence[Paper], pdfs: Path, texts: Path) -> int:
    """Keep the text of each PDF that a person saved as `<study id>.pdf`."""
    texts.mkdir(parents=True, exist_ok=True)
    saved = [each for each in papers if _pdf_file(pdfs, each).exists()]

    def convert(paper: Paper) -> str:
        text = read_pdf(_pdf_file(pdfs, paper).read_bytes(), paper.title)
        if text is None:
            return "not readable as this study"

        keep_text(texts, paper.id, text)
        return f"{len(text):,} characters"

    return run_jobs(saved, convert, workers=1, name=_id_of)


def _id_of(paper: Paper) -> str:
    return paper.id


def _pdf_file(pdfs: Path, paper: Paper) -> Path:
    return pdfs / f"{paper.id}.pdf"
