"""Proves that a finding comes from its paper. Whatever fails here is not published."""

import re

from collections.abc import Iterator
from functools import lru_cache
from unicodedata import combining, normalize

import msgspec

from clima_peru.finding_record import LINE_HYPHEN
from clima_peru.numbers import numbers_in, rounded_in
from clima_peru.paper import Study
from clima_peru.reading.finding import Finding, Passage, Reading


MIN_QUOTE = 40
MAX_QUOTE = 600

YEAR = re.compile(r"\b(?:1[6-9]|20)\d\d\b")
DAY = re.compile(r"\b(\d{1,2})(?= de [a-zA-Z])")
NOT_LETTER = re.compile(r"[\W_]+")
# What a PDF's own fonts leave: control characters, private ones and Tamil letters.
BROKEN_LETTER = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u0b80-\u0bff\ue000-\uf8ff\ufffd]")


def faults_of(reading: Reading, text: str) -> Iterator[tuple[str, str]]:
    """Each thing the text of a study does not prove, and why."""
    for finding in reading.findings:
        if reason := fault(finding, reading.study, text):
            yield finding.message, reason
    for passage in _passages(reading):
        if reason := passage_fault(passage, text):
            yield passage.text, reason


def proven(reading: Reading, text: str) -> Reading:
    """The reading with only what the text proves."""
    method = reading.method
    return msgspec.structs.replace(
        reading,
        findings=[each for each in reading.findings if fault(each, reading.study, text) is None],
        method=method if method and passage_fault(method, text) is None else None,
        recommendations=[
            each for each in reading.recommendations if passage_fault(each, text) is None
        ],
    )


def _passages(reading: Reading) -> list[Passage]:
    return [*([reading.method] if reading.method else []), *reading.recommendations]


def fault(finding: Finding, study: Study, text: str) -> str | None:
    """Why the finding cannot be published, or None when it holds."""
    if reason := _quote_fault(finding.quote, text):
        return reason
    if letters_of(finding.explanation).startswith(letters_of(finding.message)):
        return "the explanation repeats the message"

    figure = numbers_in(finding.figure.value if finding.figure else "")
    # A date or a name is often set out in another sentence, so its number may come from there.
    dates = set(YEAR.findall(finding.message)) | set(DAY.findall(finding.message))
    names = numbers_in(f"{study.title} {finding.place or ''}")
    claimed = numbers_in(finding.message) - dates - names
    invented = (figure | claimed) - numbers_in(finding.quote) - rounded_in(finding.quote)
    if invented:
        return f"the quote lacks {', '.join(sorted(invented))}"

    said = dates | numbers_in(finding.explanation)
    elsewhere = said - _source_numbers(text) - {str(study.year)}
    if elsewhere:
        return f"the paper lacks {', '.join(sorted(elsewhere))}"
    return None


def passage_fault(passage: Passage, text: str) -> str | None:
    """Why what a study says of itself cannot be published, or None when it holds."""
    if reason := _quote_fault(passage.quote, text):
        return reason

    invented = numbers_in(passage.text) - _source_numbers(text)
    if invented:
        return f"the paper lacks {', '.join(sorted(invented))}"
    return None


def _quote_fault(quote: str, text: str) -> str | None:
    if not MIN_QUOTE <= len(quote) <= MAX_QUOTE:
        return "the quote is too short or too long"
    # The site shows a hyphen where the PDF split a word between lines.
    if BROKEN_LETTER.search(quote.replace(LINE_HYPHEN, "-")):
        return "the quote has letters its PDF lost"
    if letters_of(quote) not in _source_letters(text):
        return "the quote is not in the paper"
    return None


# Everything a study says is held against the same text, which may be a whole book.
@lru_cache(maxsize=32)
def _source_letters(text: str) -> str:
    return letters_of(text)


@lru_cache(maxsize=32)
def _source_numbers(text: str) -> frozenset[str]:
    return frozenset(numbers_in(text) | rounded_in(text))


def letters_of(text: str) -> str:
    """Only plain letters and digits: a PDF breaks lines, joins letters and loses accents."""
    apart = normalize("NFKD", text).lower()
    return NOT_LETTER.sub("", "".join(each for each in apart if not combining(each)))
