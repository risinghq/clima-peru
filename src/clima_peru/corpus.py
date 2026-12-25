"""Turns OpenAlex records into the papers the site shows."""

import html
import re

from collections.abc import Iterable

from clima_peru.labels import approaches_of, is_about_peru_climate, regions_of, topics_of
from clima_peru.openalex import Authorship, Work
from clima_peru.paper import Author, Paper


TAG = re.compile(r"<[^>]+>")
NOT_WORD = re.compile(r"\W+")
ABSTRACT_HEADING = re.compile(r"^(?:abstract|resumen|summary)\b[\s.:]*", re.IGNORECASE)

# OpenAlex keeps these as works, but they are parts of a paper or a data file.
EXCLUDED_KINDS = {
    "book-review",
    "dataset",
    "erratum",
    "other",
    "paratext",
    "peer-review",
    "reference-entry",
    "software",
    "supplementary-materials",
}
# Issues of a serial forecast, not studies.
BULLETIN = re.compile(
    r"^(?:bolet[ií]n|monitoreo y umbrales|pron[oó]stico|condici[oó]n(?:es)? t[eé]rmicas?"
    r"|informe t[eé]cnico (?:senamhi|enfen|n[°º.]))",
    re.IGNORECASE,
)


def select_papers(works: Iterable[Work]) -> list[Paper]:
    """The papers about Peru's climate, one for each title and year."""
    papers = [paper for work in works if (paper := _read_paper(work))]
    papers.sort(key=lambda paper: (paper.citations, len(paper.abstract)))

    # The most cited copy comes last, so it is the one that stays.
    return list({_title_key(paper): paper for paper in papers}.values())


def _read_paper(work: Work) -> Paper | None:
    title = _clean(work.display_name or "")
    abstract = ABSTRACT_HEADING.sub("", _clean(_abstract(work)))
    text = f"{title}. {abstract}"

    if work.is_retracted or work.type in EXCLUDED_KINDS:
        return None
    if not title or not work.publication_year or BULLETIN.match(title):
        return None
    if not is_about_peru_climate(text):
        return None

    location = work.primary_location
    source = location and location.source

    return Paper(
        id=work.id.rsplit("/", 1)[-1],
        title=title,
        abstract=abstract,
        year=work.publication_year,
        language=work.language or "",
        kind=work.type,
        source=source.display_name if source else None,
        authors=[_read_author(each) for each in work.authorships],
        citations=work.cited_by_count,
        doi=work.doi and work.doi.removeprefix("https://doi.org/"),
        url=work.doi or (location and location.landing_page_url) or work.id,
        open_url=work.open_access.oa_url,
        topics=topics_of(title, abstract),
        approaches=approaches_of(title, abstract),
        regions=regions_of(text),
    )


def _read_author(authorship: Authorship) -> Author:
    institutions = [each.display_name for each in authorship.institutions if each.display_name]
    return Author(name=authorship.author.display_name or "", institutions=institutions)


def _abstract(work: Work) -> str:
    positions = work.abstract_inverted_index or {}
    words = sorted((place, word) for word, places in positions.items() for place in places)
    return " ".join(word for _, word in words)


def _clean(text: str) -> str:
    # Some records escape their markup twice.
    plain = TAG.sub(" ", html.unescape(html.unescape(text)))
    return " ".join(plain.split())


def _title_key(paper: Paper) -> tuple[str, int]:
    return NOT_WORD.sub(" ", paper.title.lower()).strip(), paper.year
