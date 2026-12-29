"""The `clima` command: reads papers, answers questions and builds the file the API serves."""

import argparse
import gzip

from collections.abc import Sequence
from pathlib import Path

import msgspec

from clima_peru.answering.write import load_answers, write_answers
from clima_peru.corpus import keep_published_ids, select_papers
from clima_peru.embedder import Embedder
from clima_peru.finding_record import FindingRecord, records_of
from clima_peru.lareferencia import Record, fetch_records
from clima_peru.openalex import Work, fetch_candidates
from clima_peru.paper import Paper
from clima_peru.reading.library import (
    check_readings,
    describe_readings,
    download_texts,
    explain_readings,
    import_pdfs,
    judge_readings,
    label_readings,
    load_readings,
    read_papers,
)
from clima_peru.search import Filters, Library
from clima_peru.senamhi import read_list
from clima_peru.store import Store, write_store
from clima_peru.vector_cache import embed_cached


DATA = Path("data")
CANDIDATES = DATA / "candidates.json.gz"
REPOSITORIES = DATA / "repositories.json.gz"
# A person saves this one from a browser.
SENAMHI = DATA / "senamhi.json"
TEXTS = DATA / "texts"
CORPUS = DATA / "corpus.sqlite"
VECTORS = DATA / "vectors.sqlite"

# What the project publishes. Git keeps both folders, and `build` needs nothing else.
READINGS = Path("readings")
ANSWERS = Path("answers")


def fetch() -> None:
    DATA.mkdir(exist_ok=True)

    works = fetch_candidates()
    CANDIDATES.write_bytes(gzip.compress(msgspec.json.encode(works)))
    print(f"{len(works):,} candidates in {CANDIDATES}")

    records = fetch_records()
    REPOSITORIES.write_bytes(gzip.compress(msgspec.json.encode(records)))
    print(f"{len(records):,} candidates in {REPOSITORIES}")


def texts() -> None:
    download_texts(_papers(), TEXTS)


def pdfs(folder: Path) -> None:
    import_pdfs(_papers(), folder, TEXTS)


def read() -> None:
    read_papers(_papers(), TEXTS, READINGS)


def judge(before: str) -> None:
    judge_readings(_papers(), TEXTS, READINGS, before)


def explain() -> None:
    explain_readings(_papers(), TEXTS, READINGS)


def check() -> None:
    check_readings(_papers(), TEXTS, READINGS)


def describe() -> None:
    describe_readings(_papers(), TEXTS, READINGS)


def label() -> None:
    label_readings(READINGS)


def answer() -> None:
    build()

    store = Store(CORPUS)
    try:
        library = Library(store, Embedder())

        def search(phrase: str, limit: int) -> Sequence[FindingRecord]:
            return library.search(phrase, Filters(), "relevance").findings[:limit]

        write_answers(list(library.readings.values()), search, ANSWERS)
    finally:
        store.close()


def build() -> None:
    DATA.mkdir(exist_ok=True)
    readings = load_readings(READINGS)
    answers = load_answers(ANSWERS)

    findings = [record.finding for each in readings for record in records_of(each)]
    vectors = embed_cached(VECTORS, [f"{each.message} {each.explanation}" for each in findings])

    write_store(CORPUS, readings, answers, vectors)
    print(
        f"{len(readings):,} studies, {len(findings):,} findings"
        f" and {len(answers)} answers in {CORPUS}"
    )


def _papers() -> list[Paper]:
    works = msgspec.json.decode(gzip.decompress(CANDIDATES.read_bytes()), type=list[Work])
    records = msgspec.json.decode(gzip.decompress(REPOSITORIES.read_bytes()), type=list[Record])
    senamhi = read_list(SENAMHI.read_bytes()) if SENAMHI.exists() else []
    papers = select_papers(works, records, senamhi)
    return keep_published_ids(papers, [each.study for each in load_readings(READINGS)])


def main() -> None:
    parser = argparse.ArgumentParser(prog="clima", description=__doc__)
    commands = parser.add_subparsers(required=True)
    commands.add_parser("fetch", help="list the papers there are").set_defaults(run=fetch)
    commands.add_parser("texts", help="download the open full texts").set_defaults(run=texts)
    importing = commands.add_parser("pdfs", help="take the text of PDFs saved by hand")
    importing.add_argument("folder", type=Path, help="holds one <study id>.pdf per study")
    importing.set_defaults(run=pdfs)
    commands.add_parser("read", help="write findings with a model").set_defaults(run=read)
    judging = commands.add_parser("judge", help="judge old findings again with a model")
    judging.add_argument("--before", required=True, metavar="DAY", help="such as 2026-12-26")
    judging.set_defaults(run=judge)
    explaining = commands.add_parser("explain", help="rewrite explanations that add nothing")
    explaining.set_defaults(run=explain)
    checking = commands.add_parser("check", help="correct explanations the study does not support")
    checking.set_defaults(run=check)
    describing = commands.add_parser("describe", help="add how each study was made with a model")
    describing.set_defaults(run=describe)
    labelling = commands.add_parser("label", help="mark findings on adaptation and mitigation")
    labelling.set_defaults(run=label)
    commands.add_parser("answer", help="answer the questions with a model").set_defaults(run=answer)
    commands.add_parser("build", help="make the file the API serves").set_defaults(run=build)

    arguments = vars(parser.parse_args())
    arguments.pop("run")(**arguments)
