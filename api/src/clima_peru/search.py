"""Finds papers by their words and by their meaning, then filters and counts them."""

import re

from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from typing import Literal, Protocol
from unicodedata import combining, normalize

import msgspec
import numpy as np

from clima_peru.embedder import Vectors
from clima_peru.paper import Paper
from clima_peru.store import Store


Sort = Literal["relevance", "newest", "oldest", "cited"]

WORD = re.compile(r"\w+")
STOPWORDS = frozenset(
    [
        "a",
        "al",
        "ante",
        "como",
        "con",
        "cual",
        "cuales",
        "cuando",
        "de",
        "del",
        "donde",
        "el",
        "en",
        "entre",
        "es",
        "esta",
        "este",
        "la",
        "las",
        "lo",
        "los",
        "mas",
        "me",
        "mi",
        "no",
        "o",
        "para",
        "por",
        "que",
        "quien",
        "se",
        "ser",
        "si",
        "sin",
        "sobre",
        "son",
        "su",
        "sus",
        "un",
        "una",
        "y",
        "afecta",
        "afectan",
        "an",
        "and",
        "affect",
        "are",
        "by",
        "does",
        "for",
        "from",
        "how",
        "in",
        "is",
        "of",
        "on",
        "or",
        "the",
        "to",
        "what",
        "which",
        "with",
    ]
)
# Nearly every paper has these, so they tell none apart.
CORPUS_WORDS = frozenset(
    ["cambio", "climatico", "climate", "change", "peru", "peruano", "peruana", "peruvian"]
)

# Below this cosine a paper is about something else, unless it has the words.
MIN_SIMILARITY = 0.5
# What holding every word of the question adds to a paper's cosine.
WORDS_WEIGHT = 0.35
RELATED = 4


class Embeds(Protocol):
    def embed(self, texts: Sequence[str]) -> Vectors: ...


class Filters(msgspec.Struct, frozen=True):
    """Values of one facet widen the results; different facets narrow them."""

    topics: frozenset[str] = frozenset()
    regions: frozenset[str] = frozenset()
    approaches: frozenset[str] = frozenset()
    year_from: int | None = None
    year_to: int | None = None
    open_only: bool = False


class Facets(msgspec.Struct, frozen=True):
    """How many papers each value would show, given the other facets."""

    topics: dict[str, int]
    regions: dict[str, int]
    approaches: dict[str, int]


class Results(msgspec.Struct, frozen=True):
    papers: list[Paper]
    facets: Facets


class Library:
    """The whole corpus in memory; about two thousand papers take a few megabytes."""

    def __init__(self, store: Store, embedder: Embeds) -> None:
        self._store = store
        self._embedder = embedder

        papers, self._vectors = store.papers()
        self.papers = {paper.id: paper for paper in papers}
        self._ids = list(self.papers)

    def search(self, question: str, filters: Filters, sort: Sort) -> Results:
        found = self._rank(question) if question.strip() else list(self.papers.values())
        matching = [paper for paper in found if _passes(paper, filters)]

        facets = Facets(
            topics=_count(found, filters, "topics"),
            regions=_count(found, filters, "regions"),
            approaches=_count(found, filters, "approaches"),
        )
        return Results(papers=_order(matching, sort, asked=bool(question.strip())), facets=facets)

    def related(self, paper: Paper) -> list[Paper]:
        near = self._nearest(self._vectors[self._ids.index(paper.id)])
        return [self.papers[each] for each, _ in near if each != paper.id][:RELATED]

    def _rank(self, question: str) -> list[Paper]:
        words = _telling_words(question)
        held = Counter(each for word in words for each in self._store.papers_with(word))

        scores: dict[str, float] = {}
        for paper_id, similarity in self._nearest(self._embedder.embed([question])[0]):
            has_every_word = bool(words) and held[paper_id] == len(words)

            if has_every_word or similarity >= MIN_SIMILARITY:
                share = held[paper_id] / len(words) if words else 0
                scores[paper_id] = similarity + WORDS_WEIGHT * share

        return [self.papers[each] for each in sorted(scores, key=scores.__getitem__, reverse=True)]

    def _nearest(self, vector: Vectors) -> list[tuple[str, float]]:
        """Every paper with its score, nearest first."""
        scores = self._vectors @ vector
        return [(self._ids[row], float(scores[row])) for row in np.argsort(-scores)]


def _telling_words(question: str) -> set[str]:
    """The words that tell papers apart; all of them when the question has no others."""
    # Accents go, as they do in the word index.
    plain = "".join(
        letter for letter in normalize("NFD", question.lower()) if not combining(letter)
    )
    words = set(WORD.findall(plain)) - STOPWORDS
    return words - CORPUS_WORDS or words


def _passes(paper: Paper, filters: Filters, *, skip: str = "") -> bool:
    for facet in ("topics", "regions", "approaches"):
        wanted: frozenset[str] = getattr(filters, facet)
        if facet != skip and wanted and wanted.isdisjoint(getattr(paper, facet)):
            return False

    if filters.year_from is not None and paper.year < filters.year_from:
        return False
    if filters.year_to is not None and paper.year > filters.year_to:
        return False
    return paper.open_url is not None or not filters.open_only


def _count(papers: Iterable[Paper], filters: Filters, facet: str) -> dict[str, int]:
    values: Counter[str] = Counter()
    for paper in papers:
        if _passes(paper, filters, skip=facet):
            values.update(getattr(paper, facet))
    return dict(values)


def _order(papers: list[Paper], sort: Sort, *, asked: bool) -> list[Paper]:
    # With no question there is no relevance, so the newest come first.
    if sort == "relevance" and asked:
        return papers

    orders: dict[Sort, Callable[[Paper], tuple[int, int]]] = {
        "relevance": lambda paper: (-paper.year, -paper.citations),
        "newest": lambda paper: (-paper.year, -paper.citations),
        "oldest": lambda paper: (paper.year, -paper.citations),
        "cited": lambda paper: (-paper.citations, -paper.year),
    }
    return sorted(papers, key=orders[sort])
