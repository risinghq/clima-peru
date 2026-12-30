"""Turns the records of OpenAlex and of Peru's repositories into the papers to read."""

import html
import re

from collections import Counter
from collections.abc import Iterable, Sequence

import msgspec

from clima_peru.labels import (
    count_climate,
    names_climate,
    names_peru,
    names_region,
    without_accents,
)
from clima_peru.lareferencia import Record
from clima_peru.openalex import Authorship, Location, Work
from clima_peru.paper import Author, Paper, Study


TAG = re.compile(r"<[^>]+>")
NOT_WORD = re.compile(r"\W+")
ABSTRACT_HEADING = re.compile(r"^(?:abstract|resumen|summary)\b[\s.:]*", re.IGNORECASE)
DOI = re.compile(r"\b10\.\d{4,}/\S+")
# What a catalogue writes for a letter it could not read.
LOST_LETTER = "\ufffd"
EL_NINO = re.compile(rf"\b(Ni){LOST_LETTER}([oa])", re.IGNORECASE)
YEAR = re.compile(r"\d{4}")

# OpenAlex keeps these as works, but they are parts of a paper or a data file.
EXCLUDED_KINDS = {
    "book-review",
    "dataset",
    "erratum",
    "other",
    "paratext",
    "peer-review",
    "reference-entry",
    "software",
    "study-registration",
    "supplementary-materials",
}
# News for investors, which OpenAlex keeps as reports.
EXCLUDED_SOURCES = {"Emerald expert briefings"}
# Issues of a serial forecast, not studies. It looks at titles without accents.
BULLETIN = re.compile(
    r"^(?:boletin|comunicado|pronostico|condicion(?:es)? termicas?|resumen y tendencia"
    r"|tendencia climatica para|vigilancia sinoptica|sistema de monitoreo"
    r"|monitoreo (?:y umbrales|veranillos|de (?:las temperaturas|lluvia|sequias))"
    r"|precipitacion y temperaturas extremas|informe tecnico (?:senamhi|enfen|n[°º.])"
    r"|comite multisectorial .*informe tecnico)",
    re.IGNORECASE,
)
# What tells the issues of a serial apart.
ISSUE = re.compile(
    r"\d+|\b(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|setiembre|septiembre|octubre"
    r"|noviembre|diciembre)\b"
)
# This many titles that differ only in the issue make a serial.
SERIAL_ISSUES = 4
# A shorter title may belong to two studies.
DISTINCT_TITLE_WORDS = 5

# A repository record names the climate this often, unless its title does.
CLIMATE_MENTIONS = 2
# They keep theses of other universities, which the record names as the publisher.
GATHERERS = {
    "Consejo Nacional de Ciencia Tecnología e Innovación",
    "Superintendencia Nacional de Educación Superior Universitaria",
}

# LA Referencia's names for the kinds, as OpenAlex names them.
KINDS = {
    "article": "article",
    "book": "book",
    "bookPart": "book-chapter",
    "doctoralThesis": "dissertation",
    "masterThesis": "dissertation",
    "report": "report",
}


def select_papers(
    works: Iterable[Work], records: Sequence[Record] = (), senamhi: Sequence[Record] = ()
) -> list[Paper]:
    """The papers about Peru's climate, one for each title and year.

    SENAMHI's records come last, so a study keeps the id another catalogue gave it.
    """
    papers = [paper for work in works if (paper := _read_work(work))]
    papers.sort(key=lambda paper: (paper.citations, len(paper.abstract)))

    # The most cited copy comes last, so it is the one that stays.
    unique = {(_title_key(paper.title), paper.year): paper for paper in papers}
    deposits = [*filter(_is_about_perus_climate, _read_records(records)), *_read_records(senamhi)]
    return _with_deposits(list(unique.values()), deposits)


def _with_deposits(papers: Sequence[Paper], deposits: Iterable[Paper]) -> list[Paper]:
    """The papers, then the deposits that are not a copy of one."""
    chosen = {paper.id: paper for paper in papers}
    held = {key: paper.id for paper in papers for key in _identities(paper)}

    for deposit in deposits:
        same = next((held[key] for key in _identities(deposit) if key in held), None)
        if same is None:
            chosen[deposit.id] = deposit
            held |= dict.fromkeys(_identities(deposit), deposit.id)
        else:
            known = chosen[same]
            chosen[same] = msgspec.structs.replace(
                known,
                copies=list(dict.fromkeys([*known.copies, *deposit.copies])),
                licences=sorted({*known.licences, *deposit.licences}),
            )

    return list(chosen.values())


def keep_published_ids(papers: Sequence[Paper], published: Iterable[Study]) -> list[Paper]:
    """The papers, each with the id the site already gave its study.

    A search may find in OpenAlex a study first read from a repository. Its page and the
    answers that cite it need the first id.
    """
    listed = {paper.id for paper in papers}
    moved = {
        key: study.id for study in published if study.id not in listed for key in _identities(study)
    }

    def keep(paper: Paper) -> Paper:
        first = next((moved[key] for key in _identities(paper) if key in moved), None)
        if first is None or first in listed:
            return paper

        listed.add(first)
        return msgspec.structs.replace(paper, id=first)

    return [keep(paper) for paper in papers]


def _identities(paper: Study) -> list[str]:
    """What only the copies of one study share. A repository may date its copy a year later."""
    title = _title_key(paper.title)
    if len(title.split()) < DISTINCT_TITLE_WORDS:
        title = f"{title} {paper.year}"

    return [title, paper.doi.lower()] if paper.doi else [title]


def _read_work(work: Work) -> Paper | None:
    title = _mend(_clean(work.display_name or ""))
    abstract = _clean_abstract(_ordered_words(work))
    text = f"{title}. {abstract}"

    if work.is_retracted or work.type in EXCLUDED_KINDS:
        return None
    if not title or not work.publication_year or _is_bulletin(title):
        return None
    if not (names_peru(text) and names_climate(text)):
        return None

    location = work.primary_location
    source = location and location.source
    if source and source.display_name in EXCLUDED_SOURCES:
        return None

    return Paper(
        id=work.id.rsplit("/", 1)[-1],
        title=title,
        abstract=abstract,
        year=work.publication_year,
        kind=work.type,
        source=source.display_name if source else None,
        authors=[_read_author(each) for each in work.authorships],
        citations=work.cited_by_count,
        doi=work.doi and work.doi.removeprefix("https://doi.org/"),
        url=work.doi or (location and location.landing_page_url) or work.id,
        open_url=work.open_access.oa_url,
        copies=_open_addresses(work.locations),
        licences=sorted({each.license for each in work.locations if each.license}),
    )


def _open_addresses(locations: Sequence[Location]) -> list[str]:
    found = [
        url
        for each in locations
        if each.is_oa
        for url in (each.pdf_url, each.landing_page_url)
        if url
    ]
    return list(dict.fromkeys(found))


def _read_author(authorship: Authorship) -> Author:
    institutions = [each.display_name for each in authorship.institutions if each.display_name]
    return Author(name=_mend(authorship.author.display_name or ""), institutions=institutions)


def _ordered_words(work: Work) -> str:
    positions = work.abstract_inverted_index or {}
    words = sorted((place, word) for word, places in positions.items() for place in places)
    return " ".join(word for _, word in words)


def _read_records(records: Sequence[Record]) -> list[Paper]:
    issues = Counter(_serial_key(each.title) for each in records)
    singles = [each for each in records if issues[_serial_key(each.title)] < SERIAL_ISSUES]
    return [paper for each in singles if (paper := _read_record(each))]


def _is_about_perus_climate(deposit: Paper) -> bool:
    text = f"{deposit.title}. {deposit.abstract}"
    # A thesis on any subject may name the climate once in passing.
    if not names_climate(deposit.title) and count_climate(text) < CLIMATE_MENTIONS:
        return False
    # A thesis from a Peruvian university may name only the region it studies.
    return names_peru(text) or names_region(text)


def _read_record(record: Record) -> Paper | None:
    title = _clean(record.title)
    abstract = _clean_abstract(record.description)
    kind = next((KINDS[each] for each in record.format if each in KINDS), None)
    year = next((found[0] for each in record.publish_date if (found := YEAR.match(each))), None)

    if not title or not kind or not year or not record.pages or _is_bulletin(title):
        return None

    source = record.institution
    if source in GATHERERS and record.publisher:
        source = record.publisher[0]
    school = [source] if source and kind == "dissertation" else []
    authors = [*record.first_authors, *record.other_authors]
    doi = next((found[0] for each in record.dois if (found := DOI.search(each))), None)

    return Paper(
        id=record.id,
        title=title,
        abstract=abstract,
        year=int(year),
        kind=kind,
        source=source,
        authors=[Author(name=_spoken_name(each), institutions=school) for each in authors],
        citations=0,
        doi=doi,
        url=f"https://doi.org/{doi}" if doi else record.pages[0],
        open_url=record.pages[0],
        copies=[*record.pages, *record.files],
        licences=[each.lower().replace("_", "-") for each in record.licences],
    )


def _spoken_name(name: str) -> str:
    """'Quispe Mamani, Ana' as 'Ana Quispe Mamani'."""
    surnames, comma, given = name.partition(", ")
    return f"{given} {surnames}" if comma else name


def _is_bulletin(title: str) -> bool:
    return bool(BULLETIN.match(without_accents(title)))


def _serial_key(title: str) -> str:
    return _title_key(ISSUE.sub(" ", without_accents(title).lower()))


def _title_key(title: str) -> str:
    return NOT_WORD.sub(" ", title.lower()).strip()


def _clean_abstract(text: str) -> str:
    return ABSTRACT_HEADING.sub("", _clean(text))


def _mend(name: str) -> str:
    """A title or a person's name without lost letters. Only the one in El Niño can be known."""
    return EL_NINO.sub(r"\1ñ\2", name).replace(LOST_LETTER, "")


def _clean(text: str) -> str:
    # Some records escape their markup twice.
    plain = TAG.sub(" ", html.unescape(html.unescape(text)))
    return " ".join(plain.split())
