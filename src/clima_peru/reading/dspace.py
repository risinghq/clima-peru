"""Finds the files of a study in a DSpace repository, which most Peruvian universities run."""

import re

from collections.abc import Iterator

import msgspec


ITEM_PAGE = re.compile(r"(https?://[^/]+)/(?:server/api/core/)?items/([0-9a-f-]{36})")
HANDLE_PAGE = re.compile(r"(https?://[^/]+)/handle/([^/?#]+/[^/?#]+)")
# A page that its own script fills in, so it says nothing about the study.
EMPTY_PAGE = b"<ds-app></ds-app>"
# They ask programs to wait ten seconds between requests.
UNHURRIED_SITES = {"https://repositorioacademico.upc.edu.pe"}


class _Link(msgspec.Struct):
    href: str


class _Links(msgspec.Struct):
    content: _Link


class _File(msgspec.Struct):
    name: str
    size: int = msgspec.field(name="sizeBytes")
    links: _Links = msgspec.field(name="_links")


class _FilePage(msgspec.Struct):
    embedded: dict[str, list[_File]] = msgspec.field(name="_embedded", default_factory=dict)


class _Bundle(msgspec.Struct):
    name: str
    embedded: dict[str, _FilePage] = msgspec.field(name="_embedded", default_factory=dict)


class _BundlePage(msgspec.Struct):
    embedded: dict[str, list[_Bundle]] = msgspec.field(name="_embedded", default_factory=dict)


def item_address(page: str, body: bytes) -> str | None:
    """Where the repository describes the item of a page it sent empty."""
    found = HANDLE_PAGE.match(page)
    is_empty = EMPTY_PAGE in b"".join(body.split())
    if not found or not is_empty or found[1] in UNHURRIED_SITES:
        return None
    return f"{found[1]}/server/api/pid/find?id={found[2]}"


def files_address(page: str) -> str | None:
    """Where the repository lists the files of the item a page shows."""
    found = ITEM_PAGE.match(page)
    return found and f"{found[1]}/server/api/core/items/{found[2]}/bundles?embed=bitstreams"


def file_addresses(listing: bytes, max_bytes: int) -> Iterator[str]:
    """The PDFs small enough to download, then the texts the repository took from its PDFs."""
    try:
        bundles = msgspec.json.decode(listing, type=_BundlePage).embedded.get("bundles", [])
    except msgspec.DecodeError:
        return

    # The repository cuts its texts at 100,000 characters, so the PDF comes first.
    for bundle_name, ending in (("ORIGINAL", ".pdf"), ("TEXT", ".pdf.txt")):
        for bundle in bundles:
            files = bundle.embedded.get("bitstreams", _FilePage()).embedded.get("bitstreams", [])
            for file in files:
                fits = file.size <= max_bytes and file.name.lower().endswith(ending)
                if bundle.name == bundle_name and fits:
                    yield file.links.content.href
