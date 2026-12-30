"""Finds the files of a study in a DSpace repository, which most Peruvian universities run."""

import re

from collections.abc import Iterator

import msgspec


# An item or a file of a DSpace 7 repository, under either API base.
ITEM_API = re.compile(r"(https?://[^/]+)/((?:server|backend))/api/core/items/([0-9a-f-]{36})")
# A page of the repository's own site; DSpace-CRIS names it /item/ in the singular.
ITEM_PAGE = re.compile(r"(https?://[^/]+)/items?/([0-9a-f-]{36})")
# A migrated repository keeps its handles under the prefix the old site used:
# /xmlui/handle/, /jspui/handle/, /repositorio/handle/.
HANDLE_PAGE = re.compile(r"(https?://[^/]+)/(?:[\w.-]+/)*handle/([^/?#]+/[^/?#]+)")
# DSpace 6 kept the file of an item at /bitstream/<handle>/<index>/<name>.
BITSTREAM_PAGE = re.compile(r"(https?://[^/]+)/(?:[\w.-]+/)*bitstream/([^/?#]+/[^/?#]+)/\d+/")
# The file of a DSpace 7 item.
BITSTREAM_FILE = re.compile(r"(https?://[^/]+)/(?:[\w.-]+/)*bitstreams/([0-9a-f-]{36})")
# A shortener names no repository: hdl.handle.net/10396/16300, doi.org/10....
SHORTENER = re.compile(r"https?://(?:hdl\.handle\.net|(?:dx\.)?doi\.org)/")
ITEM_UUID = re.compile(rb'"uuid"\s*:\s*"([0-9a-f-]{36})"')
# A page that its own script fills in, so it says nothing about the study.
EMPTY_PAGE = b"<ds-app></ds-app>"
# They ask programs to wait ten seconds between requests.
UNHURRIED_SITES = {"https://repositorioacademico.upc.edu.pe"}
# Vanilla DSpace answers at /server/api; DSpace-CRIS at /backend/api.
API_BASES = ("server", "backend")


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


def is_shortener(address: str) -> bool:
    return bool(SHORTENER.match(address))


def handle_of(address: str) -> tuple[str, str] | None:
    """The repository and the handle an address carries, under any prefix."""
    for pattern in (HANDLE_PAGE, BITSTREAM_PAGE):
        if found := pattern.match(address):
            return found[1], found[2]
    return None


def item_searches(host: str, handle: str) -> Iterator[str]:
    """Where a repository resolves a handle, in the order worth trying."""
    for base in API_BASES:
        yield f"{host}/{base}/api/pid/find?id={handle}"


def item_parts(url: str, body: bytes) -> tuple[str, str, str] | None:
    """(host, API base, uuid) of the item a handle resolution reached."""
    if found := ITEM_API.search(url):
        return found[1], found[2], found[3]
    api = re.match(r"(https?://[^/]+)/((?:server|backend))/api", url)
    if api and (uuid := ITEM_UUID.search(body)):
        return api[1], api[2], uuid[1].decode()
    return None


def bundles_address(host: str, base: str, uuid: str) -> str:
    return f"{host}/{base}/api/core/items/{uuid}/bundles?embed=bitstreams"


def bitstream_contents(address: str) -> Iterator[str]:
    """Where the bytes of a /bitstreams/<uuid> address sit, on each API base."""
    if found := BITSTREAM_FILE.match(address):
        for base in API_BASES:
            yield f"{found[1]}/{base}/api/core/bitstreams/{found[2]}/content"


def item_addresses(page: str, body: bytes) -> Iterator[str]:
    """Where the repository may describe the item of a page it sent empty."""
    found = HANDLE_PAGE.match(page)
    is_empty = EMPTY_PAGE in b"".join(body.split())
    if found and is_empty and found[1] not in UNHURRIED_SITES:
        yield from item_searches(found[1], found[2])


def files_addresses(page: str) -> Iterator[str]:
    """Where the repository lists the files of the item a page shows or names."""
    if found := ITEM_API.search(page):
        yield bundles_address(found[1], found[2], found[3])
    elif found := ITEM_PAGE.match(page):
        for base in API_BASES:
            yield bundles_address(found[1], base, found[2])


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
