"""Reads the records of Peru's repositories from LA Referencia, which gathers them all.

They hold the theses and the reports of public institutes that OpenAlex leaves out.
"""

import time

from concurrent.futures import ThreadPoolExecutor

import httpx2
import msgspec

from clima_peru.paging import demand_whole


SEARCH = "https://buscador.lareferencia.info/api/v1/search"
PAGE_SIZE = 100
# The server refuses connections when it gets more at once.
PARALLEL_REQUESTS = 2
ATTEMPTS = 4

SUBJECTS = " OR ".join(
    (
        '"cambio climático"',
        '"climate change"',
        '"variabilidad climática"',
        '"calentamiento global"',
        '"efecto invernadero"',
        '"huella de carbono"',
        '"captura de carbono"',
        '"carbono almacenado"',
        '"El Niño"',
        "deforestación",
        "glaciar",
        "glaciares",
        "glacier",
        "sequía",
        "sequías",
        "drought",
    )
)
# This university ends every abstract with a development goal, climate action among them.
BOILERPLATE = 'instname_str:"Universidad Cesar Vallejo"'
# Each id opens with the country of the repository.
ID_PREFIX = "PE_"
QUERY = (
    f"id:{ID_PREFIX}* AND (title:({SUBJECTS}) OR topic:({SUBJECTS})"
    f" OR (description:({SUBJECTS}) AND NOT {BOILERPLATE}))"
)


class Record(msgspec.Struct):
    """The fields of a repository record the corpus uses."""

    id: str
    title: str = ""
    description: str = ""
    first_authors: list[str] = msgspec.field(name="author", default_factory=list)
    other_authors: list[str] = msgspec.field(name="author2", default_factory=list)
    format: list[str] = []
    publish_date: list[str] = msgspec.field(name="publishDate", default_factory=list)
    publisher: list[str] = []
    dois: list[str] = msgspec.field(name="identifier_str_mv", default_factory=list)
    institution: str | None = msgspec.field(name="instname_str", default=None)
    pages: list[str] = msgspec.field(name="url", default_factory=list)
    files: list[str] = msgspec.field(name="bitstream_url_str_mv", default_factory=list)
    # Such as CC_BY_NC_ND.
    licences: list[str] = msgspec.field(name="enr_license_l1_str_mv", default_factory=list)


class _Result(msgspec.Struct):
    record: Record = msgspec.field(name="rawData")


class _Page(msgspec.Struct):
    count: int = msgspec.field(name="resultCount")
    records: list[_Result] = []


def fetch_records() -> list[Record]:
    """Every record of a Peruvian repository that names a climate subject, once each."""
    with httpx2.Client(timeout=60) as client:

        def fetch(page: int) -> _Page:
            return _fetch_page(client, page)

        first = fetch(1)
        last_page = -(-first.count // PAGE_SIZE)
        with ThreadPoolExecutor(PARALLEL_REQUESTS) as pool:
            pages = [first, *pool.map(fetch, range(2, last_page + 1))]

    records = {each.record.id: each.record for page in pages for each in page.records}
    demand_whole("LA Referencia", len(records), first.count)
    return list(records.values())


def _fetch_page(client: httpx2.Client, page: int) -> _Page:
    parameters: dict[str, str | int] = {
        "lookfor": QUERY,
        "field[]": "rawData",
        "sort": "title",
        "limit": PAGE_SIZE,
        "page": page,
    }

    for attempt in range(1, ATTEMPTS):
        try:
            return _get(client, parameters)
        except httpx2.HTTPError:
            time.sleep(2**attempt)
    return _get(client, parameters)


def _get(client: httpx2.Client, parameters: dict[str, str | int]) -> _Page:
    response = client.get(SEARCH, params=parameters)
    response.raise_for_status()
    return msgspec.json.decode(response.content, type=_Page)
