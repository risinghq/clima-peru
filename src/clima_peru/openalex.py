"""Reads candidate works from OpenAlex, whose records are CC0.

Only stored-field filters are used. OpenAlex throttles keyless text search, and
`corpus.py` reads the words of each record anyway.
"""

import time

from concurrent.futures import ThreadPoolExecutor

import httpx2
import msgspec


BASE_URL = "https://api.openalex.org"
PAGE_SIZE = 100
# Numbered pages stop here. Cursor paging goes further but needs a key.
RESULT_LIMIT = 10_000
PARALLEL_REQUESTS = 5
ATTEMPTS = 4
TOO_MANY_REQUESTS = 429

CANDIDATE_FILTERS = (
    "authorships.countries:PE,sustainable_development_goals.id:13",
    "authorships.countries:PE,keywords.id:climate-change",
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
    response = client.get("/works", params=parameters)

    for attempt in range(1, ATTEMPTS):
        if response.status_code != TOO_MANY_REQUESTS:
            break
        time.sleep(2**attempt)
        response = client.get("/works", params=parameters)

    response.raise_for_status()
    return msgspec.json.decode(response.content, type=_Page)
