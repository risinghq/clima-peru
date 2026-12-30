from typing import Any

import msgspec
import pytest

from clima_peru.corpus import keep_published_ids, select_papers
from clima_peru.lareferencia import Record
from clima_peru.openalex import Work
from clima_peru.paper import Author, Paper


THESIS = "Efectos del cambio climático en los cultivos de papa de Huancavelica"


def deposit(title: str = THESIS, **changes: Any) -> Record:
    """A record with the field names LA Referencia uses."""
    fields = {
        "id": "PE_1",
        "title": title,
        "description": "",
        "author": ["Quispe Mamani, Ana"],
        "format": ["masterThesis"],
        "publishDate": ["2019"],
        "instname_str": "Universidad Nacional de Huancavelica",
        "url": ["https://hdl.handle.net/1/2"],
        "bitstream_url_str_mv": ["https://repositorio.edu.pe/tesis.pdf"],
        **changes,
    }
    return msgspec.convert(fields, Record)


def record(title: str, abstract: str = "", **changes: Any) -> Work:
    positions: dict[str, list[int]] = {}
    for place, word in enumerate(abstract.split()):
        positions.setdefault(word, []).append(place)

    fields = {
        "id": f"https://openalex.org/W{abs(hash((title, abstract)))}",
        "doi": "https://doi.org/10.1/x",
        "display_name": title,
        "publication_year": 2020,
        "language": "es",
        "type": "article",
        "is_retracted": False,
        "cited_by_count": 0,
        "abstract_inverted_index": positions or None,
        "authorships": [
            {"author": {"display_name": "Ana Quispe"}, "institutions": [{"display_name": "IGP"}]}
        ],
        "primary_location": {"source": None, "landing_page_url": None},
        "open_access": {"is_oa": False, "oa_url": None},
        **changes,
    }
    return msgspec.convert(fields, Work)


def only(source: Work) -> Paper:
    (paper,) = select_papers([source])
    return paper


def test_the_abstract_comes_back_in_order_without_markup() -> None:
    abstract = "Abstract: <jats:p>the climate of the Andes &amp; Peru</jats:p>"

    assert only(record("Rain", abstract)).abstract == "the climate of the Andes & Peru"


def test_a_title_and_a_name_show_no_letter_the_catalogue_lost() -> None:
    paper = only(
        record(
            "El Ni\ufffdo/La Ni\ufffda and rainfall in Peru",
            authorships=[{"author": {"display_name": "Kun\ufffd Shi"}, "institutions": []}],
        )
    )

    assert paper.title == "El Niño/La Niña and rainfall in Peru"
    assert [author.name for author in paper.authors] == ["Kun Shi"]


@pytest.mark.parametrize(
    "source",
    [
        record("Cambio climático en Bolivia"),
        record("Economía del Perú"),
        record("Cambio climático en el Perú", is_retracted=True),
        record("Cambio climático en el Perú", type="dataset"),
        record("Boletín climático del Perú n. 11"),
        record("Vigilancia sinóptica del clima del Perú (junio 2023)"),
    ],
)
def test_leaves_out_what_is_not_a_study_of_perus_climate(source: Work) -> None:
    assert select_papers([source]) == []


def test_keeps_the_most_cited_of_two_copies() -> None:
    title = "Glaciares y cambio climático en el Perú"
    copies = [
        record(title, "preprint", cited_by_count=1),
        record(f"{title}.", "journal", cited_by_count=9),
    ]

    assert [paper.citations for paper in select_papers(copies)] == [9]


def test_a_subject_counts_with_or_without_its_accent() -> None:
    assert only(record("Riesgo climático en el Perú"))
    assert only(record("Riesgo climatico en el Peru"))


def test_a_thesis_may_name_only_its_region() -> None:
    (paper,) = select_papers([], [deposit()])

    assert paper.kind == "dissertation"
    assert paper.year == 2019
    assert paper.authors == [
        Author("Ana Quispe Mamani", ["Universidad Nacional de Huancavelica"]),
    ]
    assert paper.copies == ["https://hdl.handle.net/1/2", "https://repositorio.edu.pe/tesis.pdf"]


@pytest.mark.parametrize(
    "records",
    [
        [deposit("Clima organizacional en una empresa de Lima")],
        [deposit("Gestión municipal en Puno", description="Menciona el cambio climático.")],
        [deposit("Efectos del cambio climático en los cultivos de Bolivia")],
        [
            deposit(f"Perspectivas del clima en el Perú, {month} 2020", id=f"PE_{month}")
            for month in ("enero", "febrero", "marzo", "abril")
        ],
    ],
    ids=["work climate", "in passing", "abroad", "serial"],
)
def test_leaves_out_deposits_that_are_not_studies_of_perus_climate(records: list[Record]) -> None:
    assert select_papers([], records) == []


def test_a_deposit_of_a_known_study_only_adds_its_copies_and_their_licences() -> None:
    journal = {"is_oa": True, "license": "cc-by", "pdf_url": "https://revista.pe/1.pdf"}
    known = record(THESIS, "Se midió en el Perú.", publication_year=2018, locations=[journal])
    assert only(known).is_free

    closer = deposit(enr_license_l1_str_mv=["CC_BY_NC_ND"])
    (paper,) = select_papers([known], [closer])

    assert paper.id.startswith("W")
    assert paper.year == 2018
    assert paper.copies[0] == "https://revista.pe/1.pdf"
    assert "https://repositorio.edu.pe/tesis.pdf" in paper.copies
    assert not paper.is_free


def test_a_published_study_keeps_its_id_when_another_catalogue_lists_it() -> None:
    published = select_papers([], [deposit()])
    listed_later = record(THESIS, "Se midió en el Perú.", publication_year=2018)
    unrelated = record("Cambio climático en el Perú", doi=None)

    papers = keep_published_ids(select_papers([listed_later, unrelated], [deposit()]), published)

    ids = {paper.title: paper.id for paper in papers}
    assert ids[THESIS] == "PE_1"
    assert ids["Cambio climático en el Perú"].startswith("W")
