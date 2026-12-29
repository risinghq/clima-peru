"""The parts of a study that a model is given."""

import re

from bisect import bisect_right
from collections.abc import Iterable
from functools import lru_cache
from itertools import accumulate
from typing import NamedTuple

from clima_peru.reading.proof import letters_of


# About 20,000 tokens. In a longer text a model passes over what is in the middle.
SECTION = 80_000
# A sentence on the edge of two sections is whole in one of them.
OVERLAP = 1_000

AROUND = 700

# What a study did is told at its start, and what it advises at its end.
ENDS = 20_000
NEAR = 10_000
CUT = "\n\n[…]\n\n"


def sections_of(text: str) -> list[str]:
    """The whole text in parts of about the same length, one after the other."""
    count = max(1, -(-len(text) // SECTION))
    size = -(-len(text) // count)
    return [text[max(0, start - OVERLAP) : start + size] for start in range(0, len(text), size)]


def passage_of(text: str, quote: str) -> str:
    """The quote with the text around it, or alone when the text does not hold it."""
    place = _place_of(text, quote)
    if place is None:
        return quote
    return text[max(0, place[0] - AROUND) : place[1] + AROUND]


def essentials_of(text: str, quotes: Iterable[str]) -> str:
    """The text, or when it is long its start, its end and what is near each quote."""
    if len(text) <= SECTION:
        return text

    places = [place for each in quotes if (place := _place_of(text, each))]
    near = [(max(0, start - NEAR), min(len(text), end + NEAR)) for start, end in places]
    parts = sorted([(0, ENDS), *near, (len(text) - ENDS, len(text))])

    joined = [parts[0]]
    for start, end in parts[1:]:
        if start > joined[-1][1]:
            joined.append((start, end))
        else:
            joined[-1] = (joined[-1][0], max(end, joined[-1][1]))
    return CUT.join(text[start:end] for start, end in joined)


def _place_of(text: str, quote: str) -> tuple[int, int] | None:
    """Where a quote starts and ends, whatever spaces and signs the text has inside it."""
    words = _words_of(text)
    letters = letters_of(quote)
    first = words.letters.find(letters)
    if first < 0:
        return None

    opening = bisect_right(words.letters_before, first) - 1
    closing = bisect_right(words.letters_before, first + len(letters) - 1) - 1
    return words.starts[opening], words.ends[closing]


class _Words(NamedTuple):
    """Where each word of a text is, in the text and among its plain letters."""

    letters: str
    letters_before: list[int]
    starts: list[int]
    ends: list[int]


# A study has several quotes, and its text may be a whole book.
@lru_cache(maxsize=32)
def _words_of(text: str) -> _Words:
    words = [(each, letters_of(each[0])) for each in re.finditer(r"\S+", text)]
    lettered = [(each, letters) for each, letters in words if letters]
    return _Words(
        letters="".join(letters for _, letters in lettered),
        letters_before=[0, *accumulate(len(letters) for _, letters in lettered[:-1])],
        starts=[each.start() for each, _ in lettered],
        ends=[each.end() for each, _ in lettered],
    )
