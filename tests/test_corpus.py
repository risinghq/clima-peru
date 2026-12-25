from typing import Any

import msgspec
import pytest

from clima_peru.corpus import select_papers
from clima_peru.openalex import Work
from clima_peru.paper import Paper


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


@pytest.mark.parametrize(
    "source",
    [
        record("Cambio climático en Bolivia"),
        record("Economía del Perú"),
        record("Cambio climático en el Perú", is_retracted=True),
        record("Cambio climático en el Perú", type="dataset"),
        record("Boletín climático del Perú n. 11"),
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


def test_a_subject_needs_the_title_or_two_mentions() -> None:
    once = record("Clima del Perú", "se menciona el dengue y nada más")
    twice = record("Clima del Perú", "el dengue sube y luego la malaria baja")

    assert "salud" not in only(once).topics
    assert "salud" in only(twice).topics


@pytest.mark.parametrize(
    ("words", "regions"),
    [
        ("física del clima", []),
        ("valles de Ica", ["ica"]),
        ("la cuenca del río Amazonas", []),
        ("la región Amazonas", ["amazonas"]),
        ("lima beans", []),
        ("nevados de la Cordillera Blanca y Cusco", ["ancash", "cusco"]),
    ],
)
def test_regions_come_from_place_names(words: str, regions: list[str]) -> None:
    assert only(record("Clima del Perú", words)).regions == regions
