"""Finds findings by their words and by their meaning, then filters and counts them."""

import re

from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from typing import Literal, Protocol
from unicodedata import combining, normalize

import msgspec
import numpy as np

from clima_peru.embedder import Vectors
from clima_peru.finding_record import FindingRecord, records_of
from clima_peru.store import Store


Sort = Literal["relevance", "interest", "newest"]
FACETS = ("zones", "topics", "regions", "kinds", "publications")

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
        "ha",
        "han",
        "hay",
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
        "pasa",
        "pasara",
        "por",
        "que",
        "quien",
        "se",
        "ser",
        "sera",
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
# Nearly every finding has these, so they tell none apart.
CORPUS_WORDS = frozenset(
    ["cambio", "climatico", "climate", "change", "clima", "peru", "peruano", "peruana", "peruvian"]
)

# Below this cosine a finding is about something else, unless it has the words.
MIN_SIMILARITY = 0.5
# What holding every word of the question adds to a finding's cosine.
WORDS_WEIGHT = 0.35
# What one step of interest adds, so of two equal matches the telling one is first.
INTEREST_WEIGHT = 0.03
RELATED = 4
# From this cosine on, two findings tell a reader the same fact.
SAME_FACT = 0.75


class Embeds(Protocol):
    def embed(self, texts: Sequence[str]) -> Vectors: ...


class Filters(msgspec.Struct, frozen=True):
    """Values of one facet widen the results; different facets narrow them."""

    zones: frozenset[str] = frozenset()
    topics: frozenset[str] = frozenset()
    regions: frozenset[str] = frozenset()
    kinds: frozenset[str] = frozenset()
    publications: frozenset[str] = frozenset()
    # The first and the last year of publication, both included.
    since: int | None = None
    until: int | None = None


class Facets(msgspec.Struct, frozen=True):
    """How many findings each value would show, given the other facets."""

    zones: dict[str, int]
    topics: dict[str, int]
    regions: dict[str, int]
    kinds: dict[str, int]
    publications: dict[str, int]


class Results(msgspec.Struct, frozen=True):
    findings: list[FindingRecord]
    facets: Facets


class Library:
    """Everything published, in memory."""

    def __init__(self, store: Store, embedder: Embeds) -> None:
        self._store = store
        self._embedder = embedder

        self.readings = {each.study.id: each for each in store.readings()}
        self.answers = {each.slug: each for each in store.answers()}

        records = [record for each in self.readings.values() for record in records_of(each)]
        self.findings = {record.id: record for record in records}
        self._ids, self._vectors = store.vectors()
        self._rows = {finding_id: row for row, finding_id in enumerate(self._ids)}

        self._answers_citing: defaultdict[str, list[str]] = defaultdict(list)
        for answer in self.answers.values():
            cited = {each for statement in answer.statements() for each in statement.findings}
            for finding_id in cited:
                self._answers_citing[finding_id].append(answer.slug)

    def search(self, question: str, filters: Filters, sort: Sort) -> Results:
        asked = bool(question.strip())
        found = self._rank(question) if asked else list(self.findings.values())

        matching = [each for each in found if _passes(each, filters)]
        if sort == "newest":
            matching.sort(key=lambda each: each.year, reverse=True)
        elif sort == "interest" or not asked:
            matching.sort(key=lambda each: (_interest_of(each), each.year), reverse=True)

        return Results(matching, Facets(**{each: _count(found, filters, each) for each in FACETS}))

    def related(self, record: FindingRecord) -> list[FindingRecord]:
        """Findings of other studies that say something close."""
        near = self.nearest(self._vector_of(record), RELATED * 4)
        return [each for each in near if each.study_id != record.study_id][:RELATED]

    def nearest(self, vector: Vectors, limit: int) -> list[FindingRecord]:
        """The findings whose meaning is closest to a vector, best first."""
        rows = np.argsort(-(self._vectors @ vector))[:limit]
        return [self.findings[self._ids[row]] for row in rows]

    def repeats(self, record: FindingRecord, told: Iterable[FindingRecord]) -> bool:
        """Whether one of the findings already told says the same."""
        vector = self._vector_of(record)
        return any(float(self._vector_of(each) @ vector) >= SAME_FACT for each in told)

    def answers_citing(self, finding_id: str) -> list[str]:
        return self._answers_citing.get(finding_id, [])

    def _rank(self, question: str) -> list[FindingRecord]:
        words = _telling_words(question)
        held = Counter(each for word in words for each in self._store.findings_with(word))
        similarities = self._vectors @ self._embedder.embed([question])[0]

        scores: dict[str, float] = {}
        for finding_id, similarity in zip(self._ids, similarities.tolist(), strict=True):
            has_every_word = bool(words) and held[finding_id] == len(words)
            if not has_every_word and similarity < MIN_SIMILARITY:
                continue

            share = held[finding_id] / len(words) if words else 0
            interest = _interest_of(self.findings[finding_id])
            scores[finding_id] = similarity + WORDS_WEIGHT * share + INTEREST_WEIGHT * interest

        ordered = sorted(scores, key=scores.__getitem__, reverse=True)
        return [self.findings[each] for each in ordered]

    def _vector_of(self, record: FindingRecord) -> Vectors:
        return self._vectors[self._rows[record.id]]


def _telling_words(question: str) -> set[str]:
    """The words that tell findings apart; all of them when the question has no others."""
    # Accents go, as they do in the word index.
    plain = "".join(
        letter for letter in normalize("NFD", question.lower()) if not combining(letter)
    )
    words = set(WORD.findall(plain)) - STOPWORDS
    return words - CORPUS_WORDS or words


def _values(record: FindingRecord, facet: str) -> list[str]:
    if facet == "kinds":
        return [record.finding.kind]
    if facet == "publications":
        return [record.publication]
    values: list[str] = getattr(record.finding, facet)
    return values


def _passes(record: FindingRecord, filters: Filters, *, skip: str = "") -> bool:
    if filters.since is not None and record.year < filters.since:
        return False
    if filters.until is not None and record.year > filters.until:
        return False

    for facet in FACETS:
        wanted: frozenset[str] = getattr(filters, facet)
        if facet != skip and wanted and wanted.isdisjoint(_values(record, facet)):
            return False
    return True


def _count(records: Iterable[FindingRecord], filters: Filters, facet: str) -> dict[str, int]:
    passing = (each for each in records if _passes(each, filters, skip=facet))
    return dict(Counter(value for each in passing for value in _values(each, facet)))


def _interest_of(record: FindingRecord) -> int:
    return record.finding.interest
