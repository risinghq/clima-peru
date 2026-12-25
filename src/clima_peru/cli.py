"""The `clima` command: reads papers, answers questions and builds the file the API serves."""

import argparse
import gzip

from collections.abc import Sequence
from pathlib import Path

import msgspec

from clima_peru.answering.write import load_answers, write_answers
from clima_peru.corpus import select_papers
from clima_peru.embedder import Embedder
from clima_peru.finding_record import FindingRecord, records_of
from clima_peru.openalex import Work, fetch_candidates
from clima_peru.paper import Paper
from clima_peru.reading.library import download_texts, load_readings, read_papers
from clima_peru.search import Filters, Library
from clima_peru.store import Store, write_store
from clima_peru.vector_cache import embed_cached


DATA = Path("data")
CANDIDATES = DATA / "candidates.json.gz"
TEXTS = DATA / "texts"
CORPUS = DATA / "corpus.sqlite"
VECTORS = DATA / "vectors.sqlite"

# What the project publishes. Git keeps both folders, and `build` needs nothing else.
READINGS = Path("readings")
ANSWERS = Path("answers")


def fetch() -> None:
    works = fetch_candidates()

    DATA.mkdir(exist_ok=True)
    CANDIDATES.write_bytes(gzip.compress(msgspec.json.encode(works)))
    print(f"{len(works):,} candidates in {CANDIDATES}")


def texts() -> None:
    download_texts(_papers(), TEXTS)


def read() -> None:
    read_papers(_papers(), TEXTS, READINGS)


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
    return select_papers(works)


def main() -> None:
    parser = argparse.ArgumentParser(prog="clima", description=__doc__)
    commands = parser.add_subparsers(required=True)
    commands.add_parser("fetch", help="list the papers there are").set_defaults(run=fetch)
    commands.add_parser("texts", help="download the open full texts").set_defaults(run=texts)
    commands.add_parser("read", help="write findings with a model").set_defaults(run=read)
    commands.add_parser("answer", help="answer the questions with a model").set_defaults(run=answer)
    commands.add_parser("build", help="make the file the API serves").set_defaults(run=build)

    parser.parse_args().run()
