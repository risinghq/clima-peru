"""Reads the list of SENAMHI's repository, of which LA Referencia holds a small part.

`scripts/list-senamhi.js` makes the list in a browser, because the site turns programs away.
"""

import re

import msgspec

from clima_peru.labels import names_weather, without_accents
from clima_peru.lareferencia import ID_PREFIX, Record


INSTITUTION = "Servicio Nacional de Meteorología e Hidrología del Perú"
ABSTRACT = re.compile(r"^dc\.description\.abstract: (.*?)(?=^dc\.|\Z)", re.MULTILINE | re.DOTALL)

# The repository's communities, with the kinds as LA Referencia names them.
FORMATS = {
    "article": "article",
    "book": "book",
    "conference": "report",
    "report": "report",
    "thesis": "masterThesis",
    "project": "report",
    "historical": "report",
}

# Forecasts and reports in a series, news of the institution and teaching material. It looks at
# titles without accents.
NOT_A_STUDY = re.compile(
    r"^(?:p(?:er|re)spectivas?\b(?! de cambios)|escenarios? probabilistic"
    r"|condiciones climaticas .*perspectiva"
    r"|(?:reporte de )?pronostico (?:hidrologic|de riesgo|meteorologic|estacional|climatic|agro)"
    r"|(?:informe|reporte|nota) (?:tecnic[oa] )?(?:senamhi|enfen)"
    r"|informe (?:de|del) (?:comision|avance|simposio|viaje)|parte hidrologico|aviso|temporada de"
    r"|monitoreo (?:de la capa de ozono|del ozono|del regimen hidrico)"
    r"|(?:evaluacion|pronostico|monitoreo).*radiacion ultravioleta"
    r"|radiacion ultravioleta-? ?b en lima|contaminacion (?:ambiental:|del aire|por gases)"
    r"|vigilancia de la (?:contaminacion|calidad)|condiciones hidrologicas en el territorio"
    r"|(?:informe tecnico\W+)?comision(?:es)? de servicio|informe tecnico\W+(?:cursillo|seminario)"
    r"|(?:informe tecnico\W+)?visita|hidrograma del|hidrometria: instructivo|indicaciones practicas"
    r"|ubicacion y construccion|declaracion de|informe del grupo|formulacion de perfiles"
    r"|memoria\b|servicio nacional .*memoria|guia|manual|instructivo|cartilla|folleto|glosario"
    r"|curso|programa de capacitacion|reglamento|normas\b|lineamientos|nociones|introduc"
    r"|popularizacion|ficha|plan |propuesta|cuidate|catalogo|directorio|participacion en"
    r"|exposicion|experiencias?\b|implementacion|revista|senamhi : revista|willay|un buen clima"
    r"|el friaje llega|en la selva, preparate|lluvias e inundaciones|radiacion solar utravioleta)"
    r"|historieta|infografia|\bboletin\b|\bspot\b|\[dataset\]|guia (?:de|para)|\btrimestre\b",
    re.IGNORECASE,
)


class Document(msgspec.Struct):
    """One entry of the list."""

    community: str
    handle: str
    title: str
    authors: list[str]
    published: str
    summary: str


def read_list(body: bytes) -> list[Record]:
    """The studies in the list. All the library is about Peru's weather, water and climate."""
    documents = msgspec.json.decode(body, type=list[Document])
    records = {each.id: each for document in documents if (each := _read_document(document))}
    return list(records.values())


def _read_document(document: Document) -> Record | None:
    found = ABSTRACT.search(document.summary)
    abstract = found[1] if found else ""

    if NOT_A_STUDY.search(without_accents(document.title)):
        return None
    if not names_weather(f"{document.title}. {abstract}"):
        return None

    return Record(
        id=f"{ID_PREFIX}senamhi_{document.handle.rsplit('/', 1)[-1]}",
        title=document.title,
        description=abstract,
        first_authors=document.authors,
        format=[FORMATS[document.community]],
        publish_date=[document.published],
        # The repository does not say at which university a thesis was written.
        institution=None if document.community == "thesis" else INSTITUTION,
        pages=[document.handle],
    )
