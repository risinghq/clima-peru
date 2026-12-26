"""Reads candidate works from OpenAlex, whose records are CC0.

Only stored-field filters are used. OpenAlex throttles keyless text search, and
`corpus.py` reads the words of each record anyway.
"""

import time

from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor

import httpx2
import msgspec


BASE_URL = "https://api.openalex.org"
PAGE_SIZE = 100
# How many ids one filter may name.
BATCH_SIZE = 50
# Numbered pages stop here. Cursor paging goes further but needs a key.
RESULT_LIMIT = 10_000
PARALLEL_REQUESTS = 5
ATTEMPTS = 4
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
# By an author in Peru, or about Peru by anyone.
CANDIDATE_FILTERS = tuple(
    f"{country},{subject}"
    for country in ("authorships.countries:PE", "keywords.id:peru")
    for subject in (
        "sustainable_development_goals.id:13",
        "keywords.id:climate-change",
        f"keywords.id:{SUBJECTS}",
    )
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
    with httpx2.Client(base_url=BASE_URL, timeout=60) as client:
        found = [work for each in CANDIDATE_FILTERS for work in _fetch_filter(client, each)]

    return list({work.id: work for work in found}.values())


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

    return [work for page in pages for work in page.results]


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
        httpx2.Client(base_url=BASE_URL, timeout=60) as client,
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

    for attempt in range(1, ATTEMPTS):
        if response.status_code != TOO_MANY_REQUESTS:
            break
        time.sleep(2**attempt)
        response = client.get("/works", params=parameters)

    response.raise_for_status()
    return response.content
