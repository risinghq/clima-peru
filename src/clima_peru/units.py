"""Puts the numbers and the units of weight that studies use into the form people use."""

import re


# A megagram is a tonne, and each larger unit is a thousand times the one before.
WEIGHTS = {
    "Mg": "toneladas",
    "Gg": "mil toneladas",
    "Tg": "millones de toneladas",
    "Pg": "mil millones de toneladas",
    "megagramos": "toneladas",
    "gigagramos": "mil toneladas",
    "teragramos": "millones de toneladas",
    "petagramos": "mil millones de toneladas",
}

# Only after a number: elsewhere Mg may be magnesium.
WEIGHT = re.compile(rf"(?<=\d )({'|'.join(WEIGHTS)})\b")
CARBON = re.compile(r"(?<=toneladas) C\b(?!O)")
PER_HECTARE = re.compile(r"(?: ?/ ?ha\b| ha[−-]1)")
PER_YEAR = re.compile(r"(?: ?/ ?año\b| año[−-]1)")
# The point only marks thousands in these texts, whose decimals have a comma. One comma may be
# either, so only two of them are sure to mark thousands.
THOUSANDS = re.compile(r"(?<![\w.,-])[1-9]\d{0,2}(?:(?:\.\d{3})+|(?:,\d{3}){2,})(?![\d.]|,\d{3})")


def in_plain_form(text: str) -> str:
    text = THOUSANDS.sub(lambda found: re.sub(r"[.,]", "\u00a0", found[0]), text)

    plain = WEIGHT.sub(lambda found: WEIGHTS[found[1]], text)
    if plain == text:
        return text

    plain = CARBON.sub(" de carbono", plain)
    plain = PER_HECTARE.sub(" por hectárea", plain)
    return PER_YEAR.sub(" al año", plain)
