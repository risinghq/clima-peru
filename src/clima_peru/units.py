"""Puts the units of weight that studies use into the ones people use."""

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


def in_plain_units(text: str) -> str:
    plain = WEIGHT.sub(lambda found: WEIGHTS[found[1]], text)
    if plain == text:
        return text

    plain = CARBON.sub(" de carbono", plain)
    plain = PER_HECTARE.sub(" por hectárea", plain)
    return PER_YEAR.sub(" al año", plain)
