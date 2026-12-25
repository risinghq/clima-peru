"""Reads the numbers of a text in the forms Spanish and English write them."""

import re

from unicodedata import normalize


NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
DECIMAL = re.compile(r"\b\d{1,3}[.,]\d{1,2}\b")


def numbers_in(text: str) -> set[str]:
    """Each number without its separators, so 1,5 and 1.5 agree, as do 1 200 and 1,200."""
    joined = re.sub(r"(?<=\d)[\s\u00a0\u2009](?=\d{3}\b)", "", normalize("NFKC", text))
    return {re.sub(r"[.,]", "", each) for each in NUMBER.findall(joined)}


def rounded_in(text: str) -> set[str]:
    """Each number with decimals, as the whole number people say for it."""
    return {str(round(float(each.replace(",", ".")))) for each in DECIMAL.findall(text)}
