"""Writes findings and studies in the formats spreadsheets and reference managers read."""

import csv
import io
import re

from collections.abc import Iterable
from unicodedata import combining, normalize

from clima_peru.finding_record import FindingRecord
from clima_peru.paper import Study
from clima_peru.reading.finding import Reading


CSV_COLUMNS = (
    "id",
    "hallazgo",
    "explicacion",
    "cita_textual",
    "cifra",
    "significado_de_la_cifra",
    "tipo",
    "respuesta",
    "zonas",
    "regiones",
    "temas",
    "lugar",
    "periodo",
    "leido_de",
    "estudio",
    "titulo",
    "autores",
    "anio",
    "revista",
    "publicacion",
    "doi",
    "enlace",
    "metodo",
    "recomendaciones",
)

# The entry type of each kind of publication, as OpenAlex names the kinds.
BIBTEX_TYPES = {
    "article": "article",
    "review": "article",
    "data-paper": "article",
    "editorial": "article",
    "dissertation": "phdthesis",
    "conference-paper": "inproceedings",
    "conference-abstract": "inproceedings",
    "book-chapter": "incollection",
    "book": "book",
    "report": "techreport",
}
# The field where each entry type keeps the place that published the work.
BIBTEX_VENUES = {
    "article": "journal",
    "inproceedings": "booktitle",
    "incollection": "booktitle",
    "book": "publisher",
    "techreport": "institution",
}
RIS_TYPES = {
    "article": "JOUR",
    "review": "JOUR",
    "data-paper": "JOUR",
    "editorial": "JOUR",
    "dissertation": "THES",
    "conference-paper": "CPAPER",
    "conference-abstract": "CPAPER",
    "book-chapter": "CHAP",
    "book": "BOOK",
    "report": "RPRT",
    "preprint": "UNPB",
}

BIBTEX_SPECIAL = re.compile(r"([&%$#_{}])")
SPACES = re.compile(r"\s+")


def as_csv(rows: Iterable[tuple[FindingRecord, Reading]]) -> str:
    """One finding in each line, with its study repeated beside it."""
    text = io.StringIO()
    # Without this mark a spreadsheet reads the accents wrong.
    text.write("\ufeff")
    writer = csv.writer(text)
    writer.writerow(CSV_COLUMNS)

    for record, reading in rows:
        finding, study = record.finding, reading.study
        writer.writerow(
            [
                record.id,
                finding.message,
                finding.explanation,
                finding.quote,
                finding.figure.value if finding.figure else "",
                finding.figure.meaning if finding.figure else "",
                finding.kind,
                "; ".join(finding.responses),
                "; ".join(finding.zones),
                "; ".join(finding.regions),
                "; ".join(finding.topics),
                finding.place,
                finding.period,
                reading.source,
                study.id,
                study.title,
                "; ".join(each.name for each in study.authors),
                study.year,
                study.source or "",
                study.kind,
                study.doi or "",
                study.url,
                reading.method.text if reading.method else "",
                " ".join(each.text for each in reading.recommendations),
            ]
        )
    return text.getvalue()


def as_bibtex(studies: Iterable[Study]) -> str:
    return "\n".join(_bibtex_entry(each) for each in studies)


def as_ris(studies: Iterable[Study]) -> str:
    return "\n".join(_ris_entry(each) for each in studies)


def _bibtex_entry(study: Study) -> str:
    entry_type = BIBTEX_TYPES.get(study.kind, "misc")
    fields = {
        "title": f"{{{_bibtex_text(study.title)}}}",
        "author": " and ".join(_bibtex_text(each.name) for each in study.authors if each.name),
        "year": str(study.year),
        BIBTEX_VENUES.get(entry_type, "howpublished"): _bibtex_text(study.source or ""),
        "school": _school_of(study) if entry_type == "phdthesis" else "",
        # A DOI and an address keep their own characters.
        "doi": study.doi or "",
        "url": study.url,
    }
    lines = [f"  {name} = {{{value}}}" for name, value in fields.items() if value]
    return f"@{entry_type}{{{_bibtex_key(study)},\n" + ",\n".join(lines) + "\n}\n"


def _ris_entry(study: Study) -> str:
    lines = [
        ("TY", RIS_TYPES.get(study.kind, "GEN")),
        ("TI", _one_line(study.title)),
        *(("AU", _one_line(each.name)) for each in study.authors if each.name),
        ("PY", str(study.year)),
        ("T2", _one_line(study.source or "")),
        ("PB", _school_of(study) if study.kind == "dissertation" else ""),
        ("DO", study.doi or ""),
        ("UR", study.url),
    ]
    body = "".join(f"{tag}  - {value}\n" for tag, value in lines if value)
    return f"{body}ER  - \n"


def _bibtex_key(study: Study) -> str:
    """The surname, the year and the id, so two studies never share a key."""
    name = study.authors[0].name.split()[-1:] if study.authors else []
    plain = "".join(letter for letter in normalize("NFD", "".join(name)) if not combining(letter))
    surname = re.sub(r"[^a-z]", "", plain.lower())
    return f"{surname or 'estudio'}{study.year}{study.id}"


def _bibtex_text(text: str) -> str:
    return BIBTEX_SPECIAL.sub(r"\\\1", _one_line(text))


def _one_line(text: str) -> str:
    return SPACES.sub(" ", text).strip()


def _school_of(study: Study) -> str:
    return next((each.institutions[0] for each in study.authors if each.institutions), "")
