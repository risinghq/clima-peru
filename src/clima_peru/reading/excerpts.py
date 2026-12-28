"""The parts of a study that a model is given."""

import re


# About 20,000 tokens. A thesis is longer: its opening and its conclusions fit.
MAX_CHARACTERS = 80_000
OPENING_SHARE = 0.65

AROUND = 700
OPENING_WORDS = 6


def fitted(text: str) -> str:
    if len(text) <= MAX_CHARACTERS:
        return text

    opening = int(MAX_CHARACTERS * OPENING_SHARE)
    return f"{text[:opening]}\n[…]\n{text[opening - MAX_CHARACTERS :]}"


def passage_of(text: str, quote: str) -> str:
    """The quote with the text around it, found by its first words."""
    opening = re.findall(r"\w+", quote)[:OPENING_WORDS]
    found = re.search(r"\W+".join(map(re.escape, opening)), text)
    if found is None:
        return quote

    return text[max(0, found.start() - AROUND) : found.start() + len(quote) + AROUND]
