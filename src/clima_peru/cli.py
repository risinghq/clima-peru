"""The `clima` command: reads papers, answers questions and writes the data the site serves."""

import argparse
import gzip
import sys

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import msgspec

from clima_peru import places
from clima_peru.answering.write import load_answers, write_answers
from clima_peru.corpus import keep_published_ids, select_papers
from clima_peru.corrections import corrected, load_corrections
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
from clima_peru.reading.finding import Reading
from clima_peru.reading.library import read_studies
from clima_peru.reading.memory import Memory
from clima_peru.reading.review import write_review
from clima_peru.release import ReleaseError, load_papers, pack, publish, pull
from clima_peru.senamhi import read_list
from clima_peru.site_data import write_site_data
from clima_peru.vectors import embed_findings, embed_questions, nearest, similarities, vectors_of


def bring(evidence: bool, replace: bool) -> None:
    try:
        pull(evidence=evidence, replace=replace)
    except ReleaseError as error:
        sys.exit(str(error))


def fetch() -> None:
    places.DATA.mkdir(exist_ok=True)

    works = fetch_candidates()
    write_whole(places.CANDIDATES, gzip.compress(msgspec.json.encode(works)))
    print(f"{len(works):,} candidates in {places.CANDIDATES}")

    records = fetch_records()
    write_whole(places.REPOSITORIES, gzip.compress(msgspec.json.encode(records)))
    print(f"{len(records):,} candidates in {places.REPOSITORIES}")


# A command returns how many of its items failed.
def texts(again: bool) -> int:
    return download_texts(_papers(), places.TEXTS, again=again)


def pdfs(folder: Path) -> int:
    return import_pdfs(_papers(), folder, places.TEXTS)


def read(only: Sequence[str], limit: int | None, dry_run: bool) -> int:
    memory = Memory(places.ASKED)
    return read_studies(
        _papers(), places.TEXTS, places.READINGS, memory, only, limit, dry_run=dry_run
    )


def embed(profile: str | None) -> None:
    findings = Collection(_published_readings(), []).findings
    fresh = embed_findings(findings, places.VECTORS, profile)
    print(f"{fresh:,} new vectors, {len(findings):,} findings in {places.VECTORS}")


def update(profile: str | None) -> int:
    """Take in the studies that came out since the last time."""
    fetch()
    # Many addresses give no text. Their studies are read from the abstract.
    texts(again=False)
    failed = read(only=(), limit=None, dry_run=False)
    embed(profile)
    return failed


def answer(profile: str | None) -> int:
    collection = Collection(_published_readings(), [])
    vectors = vectors_of(collection.findings, places.VECTORS)

    def search(phrase: str, limit: int) -> Sequence[FindingRecord]:
        near = similarities(embed_questions([phrase], profile), vectors)[0]
        return [collection.findings[row] for row in nearest(near, limit)]

    readings = list(collection.readings.values())
    return write_answers(Memory(places.ASKED), readings, search, places.ANSWERS)


def prove() -> int:
    return prove_readings(_papers(), places.TEXTS, _published_readings())


def sample(sheet: Path) -> None:
    write_sheet(Memory(places.ASKED), _papers(), places.TEXTS, places.READINGS, sheet)


def repeat() -> int:
    memory = Memory(places.ASKED_AGAIN)
    repeats = places.EVALUATION / "repeat"
    return read_sample_again(memory, _papers(), places.TEXTS, places.READINGS, repeats)


def review(sheet: Path) -> None:
    write_review(_papers(), places.TEXTS, _published_readings(), sheet)


def report() -> None:
    for name, rate in evaluate(places.READINGS, places.EVALUATION):
        print(f"{name}: {rate}")
    changed = changed_since_judged(places.READINGS, places.EVALUATION)
    print(f"{changed} judged findings changed since. Draw a new sample when many have")


def build() -> None:
    collection = _collection()
    vectors = vectors_of(collection.findings, places.VECTORS)

    write_site_data(places.SITE_DATA, collection, vectors)
    print(
        f"{len(collection.readings):,} studies, {len(collection.findings):,} findings"
        f" and {len(collection.answers)} answers in {places.SITE_DATA}"
    )


def release(version: str, dry_run: bool) -> int:
    """Publish the data as it stands here, unless something in it does not hold."""
    if failed := prove():
        return failed

    collection = _collection()
    # A finding without a vector would stop the next build.
    vectors_of(collection.findings, places.VECTORS)
    pin = pack(_papers(), collection, version)
    if dry_run:
        print(f"{version} is packed in {places.RELEASE}")
    else:
        publish(pin)
        print(f"{version} is published. Commit {places.PIN}, and the next deploy uses it")
    return 0


def _collection() -> Collection:
    return Collection(_published_readings(), load_answers(places.ANSWERS))


def _published_readings() -> list[Reading]:
    return corrected(load_readings(places.READINGS), load_corrections(places.CORRECTIONS))


def _papers() -> list[Paper]:
    """The studies the catalogues list, or those of the release when no catalogue is here."""
    if not places.CANDIDATES.exists():
        return load_papers(places.PAPERS)

    works = msgspec.json.decode(gzip.decompress(places.CANDIDATES.read_bytes()), type=list[Work])
    records = msgspec.json.decode(
        gzip.decompress(places.REPOSITORIES.read_bytes()), type=list[Record]
    )
    senamhi = read_list(places.SENAMHI.read_bytes()) if places.SENAMHI.exists() else []
    papers = select_papers(works, records, senamhi)
    return keep_published_ids(papers, [each.study for each in load_readings(places.READINGS)])


def main() -> None:
    parser = argparse.ArgumentParser(prog="clima", description=__doc__)
    commands = parser.add_subparsers(required=True)

    pulling = commands.add_parser("pull", help="download the data that goes with this code")
    pulling.add_argument(
        "--evidence", action="store_true", help="also the texts and what each model answered"
    )
    pulling.add_argument("--replace", action="store_true", help="write over the data here")
    pulling.set_defaults(run=bring)

    updating = commands.add_parser("update", help="fetch, texts, read and embed, in that order")
    updating.set_defaults(run=update)
    commands.add_parser("fetch", help="list the papers there are").set_defaults(run=fetch)
    downloading = commands.add_parser("texts", help="download the open full texts")
    downloading.add_argument(
        "--again", action="store_true", help="also try the studies that gave no text"
    )
    downloading.set_defaults(run=texts)
    importing = commands.add_parser("pdfs", help="take the text of PDFs saved by hand")
    importing.add_argument("folder", type=Path, help="holds one <study id>.pdf per study")
    importing.set_defaults(run=pdfs)
    reading = commands.add_parser("read", help="run what each study lacks, with models")
    reading.add_argument("only", nargs="*", metavar="ID", help="only these studies")
    reading.add_argument("--limit", type=int, metavar="N", help="stop after this many")
    reading.add_argument("--dry-run", action="store_true", help="only say what would run")
    reading.set_defaults(run=read)
    embedding = commands.add_parser("embed", help="add the vectors of new findings")
    embedding.set_defaults(run=embed)
    answering = commands.add_parser("answer", help="answer the questions with a model")
    answering.set_defaults(run=answer)
    for each in (updating, embedding, answering):
        each.add_argument("--profile", help="the account of the Cloudflare CLI to use")

    proving = commands.add_parser("prove", help="prove every finding again, without a model")
    proving.set_defaults(run=prove)
    sampling = commands.add_parser("sample", help="write a sample of the readings to judge")
    sampling.add_argument("sheet", type=Path, help="the file to write")
    sampling.set_defaults(run=sample)
    repeating = commands.add_parser("repeat", help="read a sample a second time with a model")
    repeating.set_defaults(run=repeat)
    reviewing = commands.add_parser("review", help="write a spreadsheet for a specialist to judge")
    reviewing.add_argument("sheet", type=Path, help="the CSV file to write")
    reviewing.set_defaults(run=review)
    evaluating = commands.add_parser("evaluate", help="say how often the readings are right")
    evaluating.set_defaults(run=report)

    commands.add_parser("build", help="write the data the site serves").set_defaults(run=build)
    releasing = commands.add_parser("release", help="publish the data and pin it to this code")
    today = datetime.now(UTC).strftime("%Y.%m.%d")
    releasing.add_argument("version", nargs="?", default=today, help="by default, today's date")
    releasing.add_argument("--dry-run", action="store_true", help="only pack the files")
    releasing.set_defaults(run=release)

    arguments = vars(parser.parse_args())
    if failed := arguments.pop("run")(**arguments):
        sys.exit(f"{failed:,} failed")
