"""The `clima` command: reads papers, answers questions and writes the data the site serves."""

import argparse
import gzip
import sys

from collections.abc import Sequence
from pathlib import Path

import msgspec

from clima_peru.answering.write import load_answers, write_answers
from clima_peru.corpus import keep_published_ids, select_papers
from clima_peru.files import write_whole
from clima_peru.finding_record import FindingRecord
from clima_peru.lareferencia import Record, fetch_records
from clima_peru.openalex import Work, fetch_candidates
from clima_peru.paper import Paper
from clima_peru.published import Collection
from clima_peru.reading.audit import prove_readings
from clima_peru.reading.downloads import download_texts, import_pdfs
from clima_peru.reading.evaluation import (
    changed_since_judged,
    evaluate,
    read_sample_again,
    write_sheet,
)
from clima_peru.reading.files import load_readings
from clima_peru.reading.library import (
    check_readings,
    describe_readings,
    explain_readings,
    judge_readings,
    label_readings,
    read_papers,
)
from clima_peru.senamhi import read_list
from clima_peru.site_data import write_site_data
from clima_peru.vectors import embed_findings, embed_questions, nearest, similarities, vectors_of


DATA = Path("data")
CANDIDATES = DATA / "candidates.json.gz"
REPOSITORIES = DATA / "repositories.json.gz"
# A person saves this one from a browser.
SENAMHI = DATA / "senamhi.json"
TEXTS = DATA / "texts"

# What the project publishes. Git keeps all three, and `build` needs nothing else.
READINGS = Path("readings")
ANSWERS = Path("answers")
VECTORS = Path("vectors/findings.txt")

# A sample judged apart and a second reading of another. Git keeps both.
EVALUATION = Path("evaluation")

# Beside the built site, so a deploy uploads both as one version.
SITE_DATA = Path("web/dist/data")


def fetch() -> None:
    DATA.mkdir(exist_ok=True)

    works = fetch_candidates()
    write_whole(CANDIDATES, gzip.compress(msgspec.json.encode(works)))
    print(f"{len(works):,} candidates in {CANDIDATES}")

    records = fetch_records()
    write_whole(REPOSITORIES, gzip.compress(msgspec.json.encode(records)))
    print(f"{len(records):,} candidates in {REPOSITORIES}")


# A command returns how many of its items failed.
def texts(again: bool) -> int:
    return download_texts(_papers(), TEXTS, again=again)


def pdfs(folder: Path) -> int:
    return import_pdfs(_papers(), folder, TEXTS)


def read(again: Sequence[str]) -> int:
    return read_papers(_papers(), TEXTS, READINGS, again)


def judge(before: str) -> int:
    return judge_readings(_papers(), TEXTS, READINGS, before)


def explain() -> int:
    return explain_readings(_papers(), TEXTS, READINGS)


def check() -> int:
    return check_readings(_papers(), TEXTS, READINGS)


def describe() -> int:
    return describe_readings(_papers(), TEXTS, READINGS)


def label() -> int:
    return label_readings(READINGS)


def prove(record: bool) -> int:
    return prove_readings(_papers(), TEXTS, READINGS, record=record)


def sample(sheet: Path) -> None:
    write_sheet(_papers(), TEXTS, READINGS, sheet)


def repeat() -> int:
    return read_sample_again(_papers(), TEXTS, READINGS, EVALUATION / "repeat")


def report() -> None:
    for name, rate in evaluate(READINGS, EVALUATION):
        print(f"{name}: {rate}")
    changed = changed_since_judged(READINGS, EVALUATION)
    print(f"{changed} judged findings changed since. Draw a new sample when many have")


def embed(profile: str | None) -> None:
    findings = Collection(load_readings(READINGS), []).findings
    fresh = embed_findings(findings, VECTORS, profile)
    print(f"{fresh:,} new vectors, {len(findings):,} findings in {VECTORS}")


def answer(profile: str | None) -> int:
    collection = Collection(load_readings(READINGS), [])
    vectors = vectors_of(collection.findings, VECTORS)

    def search(phrase: str, limit: int) -> Sequence[FindingRecord]:
        near = similarities(embed_questions([phrase], profile), vectors)[0]
        return [collection.findings[row] for row in nearest(near, limit)]

    return write_answers(list(collection.readings.values()), search, ANSWERS)


def build() -> None:
    collection = Collection(load_readings(READINGS), load_answers(ANSWERS))
    vectors = vectors_of(collection.findings, VECTORS)

    write_site_data(SITE_DATA, collection, vectors)
    print(
        f"{len(collection.readings):,} studies, {len(collection.findings):,} findings"
        f" and {len(collection.answers)} answers in {SITE_DATA}"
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
    downloading = commands.add_parser("texts", help="download the open full texts")
    downloading.add_argument(
        "--again", action="store_true", help="also try the studies that gave no text"
    )
    downloading.set_defaults(run=texts)
    importing = commands.add_parser("pdfs", help="take the text of PDFs saved by hand")
    importing.add_argument("folder", type=Path, help="holds one <study id>.pdf per study")
    importing.set_defaults(run=pdfs)
    reading = commands.add_parser("read", help="write findings with a model")
    reading.add_argument(
        "--again", nargs="+", default=[], metavar="ID", help="read only these, read or not"
    )
    reading.set_defaults(run=read)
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

    proving = commands.add_parser("prove", help="prove every finding again, without a model")
    proving.add_argument(
        "--record", action="store_true", help="note in each reading the text that proves it"
    )
    proving.set_defaults(run=prove)
    sampling = commands.add_parser("sample", help="write a sample of the readings to judge")
    sampling.add_argument("sheet", type=Path, help="the file to write")
    sampling.set_defaults(run=sample)
    repeating = commands.add_parser("repeat", help="read a sample a second time with a model")
    repeating.set_defaults(run=repeat)
    evaluating = commands.add_parser("evaluate", help="say how often the readings are right")
    evaluating.set_defaults(run=report)

    embedding = commands.add_parser("embed", help="add the vectors of new findings")
    embedding.set_defaults(run=embed)
    answering = commands.add_parser("answer", help="answer the questions with a model")
    answering.set_defaults(run=answer)
    for each in (embedding, answering):
        each.add_argument("--profile", help="the account of the Cloudflare CLI to use")
    commands.add_parser("build", help="write the data the site serves").set_defaults(run=build)

    arguments = vars(parser.parse_args())
    if failed := arguments.pop("run")(**arguments):
        sys.exit(f"{failed:,} failed")
