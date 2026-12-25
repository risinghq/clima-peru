"""The shapes the corpus stores and the API returns."""

import msgspec


class Author(msgspec.Struct, frozen=True):
    name: str
    institutions: list[str]


class Paper(msgspec.Struct, frozen=True):
    id: str
    title: str
    abstract: str
    year: int
    language: str
    kind: str
    source: str | None
    authors: list[Author]
    citations: int
    doi: str | None
    url: str
    open_url: str | None
    topics: list[str]
    approaches: list[str]
    regions: list[str]
