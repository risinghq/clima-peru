"""The `clima` command: builds the corpus the API serves."""

import argparse
import gzip

from pathlib import Path

import msgspec

from clima_peru.corpus import select_papers
from clima_peru.openalex import Work, fetch_candidates
from clima_peru.store import write_store
from clima_peru.vector_cache import embed_cached


DATA = Path("data")
CANDIDATES = DATA / "candidates.json.gz"
CORPUS = DATA / "corpus.sqlite"
VECTORS = DATA / "vectors.sqlite"


def fetch() -> None:
    works = fetch_candidates()

    DATA.mkdir(exist_ok=True)
    CANDIDATES.write_bytes(gzip.compress(msgspec.json.encode(works)))
    print(f"{len(works):,} candidates in {CANDIDATES}")


def build() -> None:
    works = msgspec.json.decode(gzip.decompress(CANDIDATES.read_bytes()), type=list[Work])
    papers = select_papers(works)
    vectors = embed_cached(VECTORS, [f"{paper.title}. {paper.abstract}" for paper in papers])

    write_store(CORPUS, papers, vectors)
    print(f"{len(papers):,} papers in {CORPUS}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="clima", description=__doc__)
    commands = parser.add_subparsers(required=True)
    commands.add_parser("fetch", help="download the candidate works").set_defaults(run=fetch)
    commands.add_parser("build", help="make the corpus file").set_defaults(run=build)

    parser.parse_args().run()
