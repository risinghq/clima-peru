"""A study, and the paper it is read from."""

import msgspec


class Author(msgspec.Struct, frozen=True):
    name: str
    institutions: list[str]


class Study(msgspec.Struct, frozen=True):
    """What the site says about a study. A reading keeps it, so a build needs no download."""

    id: str
    title: str
    year: int
    # As OpenAlex names it: an article, a thesis, a preprint.
    kind: str
    source: str | None
    authors: list[Author]
    citations: int
    doi: str | None
    url: str
    open_url: str | None


class Paper(Study, frozen=True):
    """A study with what only its reader needs."""

    abstract: str
    # Addresses in Peru's repositories that may hold the full text.
    copies: list[str]


def study_of(paper: Paper) -> Study:
    return msgspec.convert(paper, Study, from_attributes=True)
