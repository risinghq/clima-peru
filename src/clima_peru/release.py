"""Packs the published data into a release anyone can download, and brings one back.

Git keeps only the pin: the version that goes with the code, and the hash of each of its files.
A folder travels as one archive of the same name.
"""

import gzip
import hashlib
import io
import shutil
import subprocess
import tarfile

from collections.abc import Iterable, Sequence
from pathlib import Path

import httpx2
import msgspec

from clima_peru import places
from clima_peru.export import csv_header, csv_row
from clima_peru.files import write_whole
from clima_peru.paper import Paper
from clima_peru.published import Collection
from clima_peru.reading.files import best_text, fingerprint, text_file
from clima_peru.reading.finding import Reading
from clima_peru.reading.memory import kept_for


DATASET = "risinghq/clima-peru"
CARD = Path(__file__).with_name("release_card.md")

# What the site is built from.
SITE = (places.READINGS, places.ANSWERS, places.VECTORS, places.EVALUATION)
# What it takes to prove the findings, and what each model answered.
EVIDENCE = (places.PAPERS, places.TEXTS, places.ASKED)
ARCHIVE = ".tar.gz"


class ReleaseError(RuntimeError):
    """A release cannot be brought here as it was published."""


class Pin(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    version: str
    # The SHA-256 of each file, by its name.
    files: dict[str, str]


def pull(*, evidence: bool, replace: bool) -> None:
    """Bring here what the pin names and is not here yet."""
    pin = _load_pin(places.PIN)
    here = _load_pin(places.PULLED).files if places.PULLED.exists() else {}
    wanted = (*SITE, *EVIDENCE) if evidence else SITE
    missing = [each for each in wanted if here.get(_name(each)) != pin.files[_name(each)]]

    # The evidence only adds to what is here. The rest would write over what changed since.
    lost = [
        str(each)
        for each in missing
        if each in SITE and each.exists() and _hash(_site_body(each)) != here.get(_name(each))
    ]
    if lost and not replace:
        raise ReleaseError(f"{pin.version} would replace {', '.join(lost)}. Allow it: --replace")

    with httpx2.Client(follow_redirects=True, timeout=300) as client:
        for place in missing:
            body = _download(client, pin, _name(place))
            _unpack(place, body)
            here[_name(place)] = pin.files[_name(place)]
            _write_pin(places.PULLED, Pin(pin.version, here))
            print(f"{place}: {len(body) / 1e6:,.1f} MB", flush=True)
    print(f"{pin.version} is here")


def pack(papers: Sequence[Paper], collection: Collection, version: str) -> Pin:
    """Write the files of a release here, and say what they are."""
    shutil.rmtree(places.RELEASE, ignore_errors=True)
    places.RELEASE.mkdir(parents=True)

    readings = collection.readings
    read = [each for each in papers if each.id in readings]
    free = {each.id for each in read if _may_publish_text(each, readings[each.id])}
    texts = [file for each in sorted(free) if (file := text_file(places.TEXTS, each)).exists()]
    # A study under another licence is listed without the words of its abstract.
    listed = [each if each.id in free else _without_abstract(each) for each in read]
    rules = {made.rules for each in readings.values() for made in each.made.values()}
    rules |= {each for answer in collection.answers for each in answer.rules.values()}

    contents = {
        **{place: _site_body(place) for place in SITE},
        places.PAPERS: _packed(b"\n".join(map(msgspec.json.encode, listed))),
        places.TEXTS: _archive(places.TEXTS, texts),
        places.ASKED: _archive(places.ASKED, kept_for(places.ASKED, rules)),
    }
    for place, body in contents.items():
        (places.RELEASE / _name(place)).write_bytes(body)
        print(f"{_name(place)}: {len(body) / 1e6:,.1f} MB")

    rows = (csv_row(each, readings[each.study_id]) for each in collection.findings)
    (places.RELEASE / "findings.csv").write_text("".join([csv_header(), *rows]), newline="")
    card = CARD.read_text().format(
        version=version,
        studies=f"{len(readings):,}",
        findings=f"{len(collection.findings):,}",
        texts=f"{len(texts):,}",
    )
    (places.RELEASE / "README.md").write_text(card)
    return Pin(version, {_name(place): _hash(body) for place, body in contents.items()})


def publish(pin: Pin) -> None:
    """Upload what was packed, name the version, and pin it."""
    _hugging_face("repos", "create", DATASET, "--type", "dataset", "--public", "--exist-ok")
    message = f"--commit-message=Release {pin.version}"
    _hugging_face("upload", DATASET, str(places.RELEASE), ".", "--type", "dataset", message)
    # It fails when the version exists, so what a pin names never changes.
    _hugging_face("repos", "tag", "create", DATASET, pin.version, "--type", "dataset")

    _write_pin(places.PIN, pin)
    _write_pin(places.PULLED, pin)


def load_papers(file: Path) -> list[Paper]:
    """The studies of a release."""
    return msgspec.json.Decoder(Paper).decode_lines(gzip.decompress(file.read_bytes()))


def _may_publish_text(paper: Paper, reading: Reading) -> bool:
    """Whether its licence allows it, and the text here is the one that was read."""
    text, _ = best_text(paper, places.TEXTS)
    return paper.is_free and fingerprint(text) == reading.text


def _without_abstract(paper: Paper) -> Paper:
    return msgspec.structs.replace(paper, abstract="")


def _name(place: Path) -> str:
    return place.name if place.suffix else f"{place.name}{ARCHIVE}"


def _site_body(place: Path) -> bytes:
    return place.read_bytes() if place.suffix else _archive(place, place.rglob("*.json"))


def _archive(folder: Path, files: Iterable[Path]) -> bytes:
    """The files, always in the same bytes: without their dates or who owned them."""
    packed = io.BytesIO()
    with tarfile.open(fileobj=packed, mode="w") as archive:
        for file in sorted(files):
            body = file.read_bytes()
            entry = tarfile.TarInfo(str(file.relative_to(folder)))
            entry.size = len(body)
            archive.addfile(entry, io.BytesIO(body))
    return _packed(packed.getvalue())


def _packed(body: bytes) -> bytes:
    return gzip.compress(body, mtime=0)


def _unpack(place: Path, body: bytes) -> None:
    if place.suffix:
        write_whole(place, body)
        return

    if place in SITE:
        shutil.rmtree(place, ignore_errors=True)
    place.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(body), mode="r:gz") as archive:
        archive.extractall(place, filter="data")


def _download(client: httpx2.Client, pin: Pin, name: str) -> bytes:
    url = f"https://huggingface.co/datasets/{DATASET}/resolve/{pin.version}/{name}"
    body = client.get(url).raise_for_status().content
    if _hash(body) != pin.files[name]:
        raise ReleaseError(f"{url} is not the file that was pinned")
    return body


def _hugging_face(*arguments: str) -> None:
    subprocess.run(["hf", *arguments], check=True)


def _load_pin(file: Path) -> Pin:
    return msgspec.json.decode(file.read_bytes(), type=Pin)


def _write_pin(file: Path, pin: Pin) -> None:
    write_whole(file, msgspec.json.format(msgspec.json.encode(pin), indent=2) + b"\n")


def _hash(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()
