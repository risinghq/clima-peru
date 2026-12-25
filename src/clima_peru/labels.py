"""Reads subjects, approaches and regions from the words of a paper.

The labels are pattern matches, not judgements: a label means the paper uses
those words. The site says so on its method page.
"""

import re

from collections.abc import Mapping


Patterns = Mapping[str, re.Pattern[str]]

# One passing mention in an abstract does not make a subject.
ABSTRACT_MENTIONS = 2


def _words(pattern: str) -> re.Pattern[str]:
    return re.compile(rf"\b(?:{pattern})", re.IGNORECASE)


def _names(pattern: str) -> re.Pattern[str]:
    """Place names keep their capital, so `Ica` is not found in `física`."""
    return re.compile(rf"\b(?:{pattern})\b")


PERU = re.compile(r"\bper(?:u|ú|uvians?|uan[oa]s?)\b", re.IGNORECASE)

CLIMATE = _words(
    r"climat|clima\b|calentamiento global|global warming|glacia|glaciar|el ni[nñ]o\b|enso\b"
    r"|drought|sequ[ií]a|greenhouse gas|efecto invernadero|deforest"
    r"|carbon (?:stock|sequest|emission|footprint)|huella de carbono"
)

TOPICS: Patterns = {
    "tiempo": _words(
        r"precipitation|rainfall|precipitaci|lluvia|temperatur|meteorolog|climatolog|monsoon"
        r"|paleoclimat|climate (?:model|projection|scenario|variab)|proyecci[oó]n clim"
        r"|escenarios? clim|variabilidad clim"
    ),
    "agua": _words(
        r"water (?:resource|supply|security|availab|manage|scarc|stress|governance)|hydrolog"
        r"|streamflow|runoff|river basin|watershed|groundwater|recursos? h[ií]dric|hidrol[oó]g"
        r"|cuencas?\b|caudal|escorrent[ií]a|disponibilidad h[ií]drica|agua potable|acu[ií]fero"
    ),
    "glaciares": _words(r"glacier|glacial|glaciar|deglacia|desglacia|ice ?cap|icefield|nevados?\b"),
    "agricultura": _words(
        r"agricult|agroforest|crops?\b|cultivos?\b|farm|livestock|ganader|potato|\bpapas?\b"
        r"|quinua|quinoa|coffee|caf[eé]\b|cacao|cocoa|maize|ma[ií]z\b|rice\b|arroz|alpaca"
        r"|food security|seguridad alimentaria"
    ),
    "bosques": _words(
        r"forest|bosque|deforest|land[- ]use|uso (?:del?|de la) (?:suelo|tierra)|mangrove"
        r"|manglar|peatland|turbera|aguajal"
    ),
    "oceano": _words(
        r"ocean|oce[aá]n|marine|marin[oa]s?\b|fisher|pesca|pesquer|anchov|upwelling"
        r"|afloramiento|aquacultur|acuicult|sea surface|superficie del mar|humboldt current"
    ),
    "biodiversidad": _words(
        r"biodivers|species|especies\b|habitats?\b|h[aá]bitats?\b|endemi[cs]|ecosystem"
        r"|ecosistema|p[aá]ramo|puna\b|bofedal"
    ),
    "riesgos": _words(
        r"flood|inundaci|landslide|deslizamiento|huaico|huayco|disaster|desastre|drought"
        r"|sequ[ií]a|frost|heladas?\b|heat ?wave|ola de calor|glof|early warning|alerta temprana"
        r"|extreme (?:rain|precip|event|weather)|eventos? extremos?"
    ),
    "el-nino": _words(r"el ni[nñ]o\b(?! (?:y|o) (?:la ni[nñ]a|adolescente))|la ni[nñ]a\b|enso\b"),
    "salud": _words(
        r"health|salud\b|disease|enfermedad|dengue|malaria|mortality|mortalidad|nutrici[oó]n"
        r"|nutrition|epidemi"
    ),
    "energia": _words(
        r"renewable|renovable|solar (?:energy|power|panel|photo)|energ[ií]a|energy|photovoltaic"
        r"|fotovolt|wind (?:power|farm|energy)|e[oó]lic|hydropower|hidroel[eé]ctric|biofuel"
        r"|biocombustible|biogas"
    ),
    "ciudades": _words(
        r"urban|ciudad|cities\b|city\b|transport|vivienda|housing|building|edificaci"
        r"|construcci[oó]n sostenible"
    ),
    "residuos": _words(
        r"solid waste|municipal waste|waste management|residuos|landfill|relleno sanitario"
        r"|wastewater|aguas residuales|recycl|recicla|compost"
    ),
    "sociedad": _words(
        r"polic(?:y|ies)\b|pol[ií]ticas?\b|governance|gobernanza|legislat|derecho|indigenous"
        r"|ind[ií]gena|percep|education|educaci[oó]n|gender|g[eé]nero|migra(?:tion|ci[oó]n)"
    ),
}

APPROACHES: Patterns = {
    "adaptacion": _words(r"adaptation|adaptaci[oó]n|adaptive|adaptativ|resilien|vulnerab"),
    "mitigacion": _words(
        r"mitigat(?:e|ion|ing) (?:of )?(?:climate|greenhouse|ghg|carbon|emission)"
        r"|climate (?:change )?mitigation|mitigaci[oó]n (?:del?|al) (?:cambio|gases|gei|calenta)"
        r"|greenhouse gas|gases de efecto invernadero|carbon (?:stock|sequest|storage|footprint"
        r"|emission|neutral)|huella de carbono|secuestro de carbono|captura de carbono"
        r"|decarboni|descarboni|redd\+"
    ),
}

# A region is known by its name and by places that lie in no other region.
REGIONS: Patterns = {
    # The bare name is also a river and a Brazilian state.
    "amazonas": _names(
        r"(?:regi[oó]n|[Dd]epartamento|[Dd]epartment) (?:de |of )?Amazonas"
        r"|Amazonas (?:[Rr]egion|[Dd]epartment)|Amazonas,? \(?Per[uú]|Chachapoyas|Condorcanqui"
        r"|Bagua|Rodr[ií]guez de Mendoza"
    ),
    "ancash": _names(
        r"[AÁ]ncash|Cordillera Blanca|Huascar[aá]n|Huaraz|Callej[oó]n de Huaylas|Chimbote"
        r"|Pastoruri|Palcacocha|Huarmey"
    ),
    "apurimac": _names(r"Apur[ií]mac|Abancay|Andahuaylas"),
    "arequipa": _names(r"Arequipa|Coropuna|Colca|Camana|Caman[aá]|Mollend[oi]"),
    "ayacucho": _names(r"Ayacucho|Huamanga|Pampa Galeras"),
    "cajamarca": _names(r"Cajamarca|Ja[eé]n|Celend[ií]n|Cutervo"),
    "callao": _names(r"Callao"),
    "cusco": _names(
        r"Cus[cz]o|Quelccaya|Vilcanota|Ausangate|Mach?u Picchu|Urubamba|Sibinacocha|Espinar"
    ),
    "huancavelica": _names(r"Huancavelica|Tayacaja"),
    "huanuco": _names(r"Hu[aá]nuco|Tingo Mar[ií]a|Huayhuash"),
    "ica": _names(r"Ica|Pisco|Paracas|Chincha|Nazca|Nasca"),
    "junin": _names(r"Jun[ií]n|Mantaro|Huancayo|Huaytapallana|Satipo|Chanchamayo"),
    "la-libertad": _names(r"La Libertad|Trujillo|Virú|Chicama|Huamachuco"),
    "lambayeque": _names(r"Lambayeque|Chiclayo|Chancay-Lambayeque|Olmos"),
    "lima": _names(r"Lima(?! beans?)|R[ií]mac|Ca[nñ]ete|Yauyos|Huaura|Huaral|Lomas de Lachay"),
    "loreto": _names(r"Loreto|Iquitos|Pacaya|Maynas|Pastaza|Nanay"),
    "madre-de-dios": _names(r"Madre de Dios|Tambopata|Puerto Maldonado|Man[uú]"),
    "moquegua": _names(r"Moquegua|Ilo|Ubinas"),
    "pasco": _names(r"Pasco|Oxapampa|Yanachaga"),
    "piura": _names(r"Piura|Sechura|Paita|Chulucanas|Ayabaca|Huancabamba|Sullana"),
    "puno": _names(r"Puno|Titicaca|Juliaca|Altiplano peruano|Peruvian Altiplano|Azángaro"),
    "san-martin": _names(
        r"(?:[Rr]egi[oó]n|[Dd]epartamento|[Dd]epartment) (?:de |of )?San Mart[ií]n"
        r"|San Mart[ií]n (?:[Rr]egion|[Dd]epartment)|San Mart[ií]n,? \(?Per[uú]"
        r"|Tarapoto|Moyobamba|Rioja|Juanju[ií]"
    ),
    "tacna": _names(r"Tacna|Caplina|Locumba"),
    "tumbes": _names(r"Tumbes|Zarumilla"),
    "ucayali": _names(r"Ucayali|Pucallpa|Yarinacocha|Atalaya"),
}


def is_about_peru_climate(text: str) -> bool:
    return bool(PERU.search(text) and CLIMATE.search(text))


def topics_of(title: str, abstract: str) -> list[str]:
    return [slug for slug, words in TOPICS.items() if _is_subject(words, title, abstract)]


def approaches_of(title: str, abstract: str) -> list[str]:
    return [slug for slug, words in APPROACHES.items() if _is_subject(words, title, abstract)]


def regions_of(text: str) -> list[str]:
    return [slug for slug, names in REGIONS.items() if names.search(text)]


def _is_subject(words: re.Pattern[str], title: str, abstract: str) -> bool:
    return bool(words.search(title)) or len(words.findall(abstract)) >= ABSTRACT_MENTIONS
