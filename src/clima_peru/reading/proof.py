"""Proves that a finding comes from its paper. Whatever fails here is not published."""

import re

from unicodedata import combining, normalize

from clima_peru.numbers import numbers_in, rounded_in
from clima_peru.paper import Paper
from clima_peru.reading.finding import Finding


MIN_QUOTE = 40
MAX_QUOTE = 600

YEAR = re.compile(r"\b(?:1[6-9]|20)\d\d\b")
DAY = re.compile(r"\b(\d{1,2})(?= de [a-zA-Z])")
NOT_LETTER = re.compile(r"[\W_]+")


def fault(finding: Finding, paper: Paper, text: str) -> str | None:
    """Why the finding cannot be published, or None when it holds."""
    if not MIN_QUOTE <= len(finding.quote) <= MAX_QUOTE:
        return "the quote is too short or too long"
    if _letters(finding.quote) not in _letters(text):
        return "the quote is not in the paper"
    if _letters(finding.explanation).startswith(_letters(finding.message)):
        return "the explanation repeats the message"

    figure = numbers_in(finding.figure.value if finding.figure else "")
    # A date or a name is often set out in another sentence, so its number may come from there.
    dates = set(YEAR.findall(finding.message)) | set(DAY.findall(finding.message))
    names = numbers_in(f"{paper.title} {finding.place or ''}")
    claimed = numbers_in(finding.message) - dates - names
    invented = (figure | claimed) - numbers_in(finding.quote) - rounded_in(finding.quote)
    if invented:
        return f"the quote lacks {', '.join(sorted(invented))}"

    elsewhere = (
        (dates | numbers_in(finding.explanation))
        - numbers_in(f"{paper.year} {text}")
        - rounded_in(text)
    )
    if elsewhere:
        return f"the paper lacks {', '.join(sorted(elsewhere))}"
    return None


def _letters(text: str) -> str:
    """Only plain letters and digits: a PDF breaks lines, joins letters and loses accents."""
    apart = normalize("NFKD", text).lower()
    return NOT_LETTER.sub("", "".join(each for each in apart if not combining(each)))
