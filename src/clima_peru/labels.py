"""The labels a finding may have, and the words that make a paper one about Peru's climate."""

import re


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

PERU = re.compile(r"\bper(?:u|ú|uvians?|uan[oa]s?)\b", re.IGNORECASE)

CLIMATE = re.compile(
    r"\b(?:climat|clima\b|calentamiento global|global warming|glacia|glaciar|el ni[nñ]o\b|enso\b"
    r"|drought|sequ[ií]a|greenhouse gas|efecto invernadero|deforest"
    r"|carbon (?:stock|sequest|emission|footprint)|huella de carbono)",
    re.IGNORECASE,
)


def is_about_peru_climate(text: str) -> bool:
    return bool(PERU.search(text) and CLIMATE.search(text))
