"""The labels a finding may have, and the words that make a paper one about Peru's climate."""

import re

from unicodedata import combining, normalize


TOPICS = (
    "tiempo",
    "agua",
    "glaciares",
    "agricultura",
    "bosques",
    "oceano",
    "biodiversidad",
    "riesgos",
    "el-nino",
    "salud",
    "energia",
    "ciudades",
    "residuos",
    "sociedad",
)

REGIONS = (
    "amazonas",
    "ancash",
    "apurimac",
    "arequipa",
    "ayacucho",
    "cajamarca",
    "callao",
    "cusco",
    "huancavelica",
    "huanuco",
    "ica",
    "junin",
    "la-libertad",
    "lambayeque",
    "lima",
    "loreto",
    "madre-de-dios",
    "moquegua",
    "pasco",
    "piura",
    "puno",
    "san-martin",
    "tacna",
    "tumbes",
    "ucayali",
)

# These look at words without accents.
PERU = re.compile(r"\bper(?:u|uvians?|uan[oa]s?)\b", re.IGNORECASE)
REGION = re.compile(
    rf"\b(?:{'|'.join(each.replace('-', ' ') for each in REGIONS)})\b", re.IGNORECASE
)
CLIMATE = re.compile(
    r"\b(?:climat|clima\b(?! (?:organizacional|laboral|institucional|social|escolar|familiar))"
    r"|calentamiento global|global warming|glacia|el nino\b|enso\b"
    r"|drought|sequia|greenhouse gas|efecto invernadero|deforest"
    r"|carbon (?:stock|sequest|emission|footprint)|huella de carbono)",
    re.IGNORECASE,
)


# Wider than the climate: what a weather service measures.
WEATHER = re.compile(
    r"\b(?:lluvia|precipitaci|temperatura|helada|friaje|nevada|granizad|viento|radiacion|nub"
    r"|inundaci|avenida|caudal|escorrentia|huaico|flujos? de (?:detrito|lodo)|hidro(?:log|met|clim)"
    r"|meteorolog|agrometeorolog|atmosfer|evapotrans|balance hidric|olas? de (?:calor|frio)"
    r"|rainfall|precipitation|temperature|frost|snow|wind|flood|streamflow|runoff|hydrolog"
    r"|hydro(?:met|clim)|atmospher|evapotrans|heat ?wave|cold)",
    re.IGNORECASE,
)


def names_peru(text: str) -> bool:
    return bool(PERU.search(without_accents(text)))


def names_region(text: str) -> bool:
    return bool(REGION.search(without_accents(text)))


def names_climate(text: str) -> bool:
    return count_climate(text) > 0


def names_weather(text: str) -> bool:
    return names_climate(text) or bool(WEATHER.search(without_accents(text)))


def count_climate(text: str) -> int:
    return len(CLIMATE.findall(without_accents(text)))


def without_accents(text: str) -> str:
    return "".join(each for each in normalize("NFD", text) if not combining(each))
