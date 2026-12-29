"""Reads candidate works from OpenAlex, whose records are CC0.

A page of a text search costs ten times a page of any other filter. All of them
together cost more than the daily budget without a key, and less than the one of a free key.
"""

import os
import time

from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor

import httpx2
import msgspec

from clima_peru.paging import demand_whole


BASE_URL = "https://api.openalex.org"
PAGE_SIZE = 100
# How many ids one filter may name.
BATCH_SIZE = 50
# Numbered pages stop here. Cursor paging goes further but needs a key.
RESULT_LIMIT = 10_000
PARALLEL_REQUESTS = 5
# In seconds. A new account may spend a tenth of its daily budget every five minutes. Once the
# whole budget is spent, OpenAlex asks for a wait of hours, which ends the command.
LONGEST_WAIT = 300
TOO_MANY_REQUESTS = 429

# Subjects whose studies often leave out the words "climate change".
SUBJECTS = "|".join(
    (
        "air-pollution",
        "biodiversity",
        "carbon-sequestration",
        "deforestation",
        "drought",
        "el-nino-southern-oscillation",
        "flood",
        "glacier",
        "greenhouse-gas",
        "precipitation",
        "upwelling",
        "water-resources",
    )
)
CLIMATE_ACTION = "sustainable_development_goals.id:13"
KEYWORDS = ("keywords.id:climate-change", f"keywords.id:{SUBJECTS}")
# The forms `labels.PERU` accepts.
NAMES_PERU = "title_and_abstract.search:(peru OR peruvian OR peruano OR peruana)"
# Together, the works about climate action that name Peru pass the limit of numbered pages.
PERIODS = ("<2015", "2015-2020", "2021-2023", ">2023")

CANDIDATE_FILTERS = (
    # By an author in Peru.
    *(f"authorships.countries:PE,{each}" for each in (CLIMATE_ACTION, *KEYWORDS)),
    # By anyone, about Peru.
    *(f"{NAMES_PERU},{each}" for each in KEYWORDS),
    *(f"{NAMES_PERU},{CLIMATE_ACTION},publication_year:{each}" for each in PERIODS),
)


class Named(msgspec.Struct):
    display_name: str | None = None


class Authorship(msgspec.Struct):
    author: Named
    institutions: list[Named]


class Location(msgspec.Struct):
    source: Named | None = None
    landing_page_url: str | None = None


class OpenAccess(msgspec.Struct):
    oa_url: str | None = None


class Work(msgspec.Struct):
    """The fields of an OpenAlex work the corpus uses."""

    id: str
    doi: str | None
    display_name: str | None
    publication_year: int | None
    language: str | None
    type: str
    is_retracted: bool
    cited_by_count: int
    # Each word with its positions, which is how OpenAlex gives an abstract.
    abstract_inverted_index: dict[str, list[int]] | None
    authorships: list[Authorship]
    primary_location: Location | None
    open_access: OpenAccess


class _Meta(msgspec.Struct):
    count: int


class _Page(msgspec.Struct):
    meta: _Meta
    results: list[Work]


class Copy(msgspec.Struct):
    """One place that holds a work."""

    is_oa: bool = False
    pdf_url: str | None = None
    landing_page_url: str | None = None


class _Copies(msgspec.Struct):
    id: str
    locations: list[Copy]


class _CopiesPage(msgspec.Struct):
    results: list[_Copies]


def fetch_candidates() -> list[Work]:
    """Every work that matches a candidate filter, once each."""
    with _open_client() as client:
        found = [work for each in CANDIDATE_FILTERS for work in _fetch_filter(client, each)]

    return list({work.id: work for work in found}.values())


def _open_client() -> httpx2.Client:
    key = os.environ.get("OPENALEX_API_KEY")
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    return httpx2.Client(base_url=BASE_URL, headers=headers, timeout=60)


def _fetch_filter(client: httpx2.Client, work_filter: str) -> list[Work]:
    first = _fetch_page(client, work_filter, 1)
    total = first.meta.count

    if total > RESULT_LIMIT:
        message = f"{total:,} works match {work_filter}; numbered pages stop at {RESULT_LIMIT:,}"
        raise ValueError(message)

    def fetch(page: int) -> _Page:
        return _fetch_page(client, work_filter, page)

    last_page = -(-total // PAGE_SIZE)
    with ThreadPoolExecutor(PARALLEL_REQUESTS) as pool:
        pages = [first, *pool.map(fetch, range(2, last_page + 1))]

    works = {work.id: work for page in pages for work in page.results}
    demand_whole(f"OpenAlex, for {work_filter},", len(works), total)
    return list(works.values())


def _fetch_page(client: httpx2.Client, work_filter: str, page: int) -> _Page:
    parameters: dict[str, str | int] = {
        "filter": work_filter,
        "select": ",".join(Work.__struct_fields__),
        "sort": "cited_by_count:desc",
        "per_page": PAGE_SIZE,
        "page": page,
    }
    return msgspec.json.decode(_get_works(client, parameters), type=_Page)


def fetch_open_copies(ids: Sequence[str]) -> dict[str, list[str]]:
    """The addresses of the open copies of each work, by its short id."""
    batches = [ids[start : start + BATCH_SIZE] for start in range(0, len(ids), BATCH_SIZE)]

    with (
        _open_client() as client,
        ThreadPoolExecutor(PARALLEL_REQUESTS) as pool,
    ):

        def fetch(batch: Sequence[str]) -> _CopiesPage:
            return _fetch_copies(client, batch)

        pages = list(pool.map(fetch, batches))

    return {
        work.id.rpartition("/")[2]: _addresses(work.locations)
        for page in pages
        for work in page.results
    }


def _fetch_copies(client: httpx2.Client, ids: Sequence[str]) -> _CopiesPage:
    parameters: dict[str, str | int] = {
        "filter": f"openalex:{'|'.join(ids)}",
        "select": "id,locations",
        "per_page": BATCH_SIZE,
    }
    return msgspec.json.decode(_get_works(client, parameters), type=_CopiesPage)


def _addresses(copies: Sequence[Copy]) -> list[str]:
    found = [
        url for copy in copies if copy.is_oa for url in (copy.pdf_url, copy.landing_page_url) if url
    ]
    return list(dict.fromkeys(found))


def _get_works(client: httpx2.Client, parameters: dict[str, str | int]) -> bytes:
    response = client.get("/works", params=parameters)
    pause, waited = 1, 0

    while response.status_code == TOO_MANY_REQUESTS:
        pause = max(2 * pause, int(response.headers.get("Retry-After", 0)))
        waited += pause
        if waited > LONGEST_WAIT:
            break
        time.sleep(pause)
        response = client.get("/works", params=parameters)

    response.raise_for_status()
    return response.content
