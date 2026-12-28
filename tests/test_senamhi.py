from typing import Any

import msgspec
import pytest

from clima_peru.corpus import select_papers
from clima_peru.senamhi import read_list


def entry(title: str, **changes: Any) -> dict[str, Any]:
    """An entry as `scripts/list-senamhi.js` saves it."""
    return {
        "community": "report",
        "handle": "https://hdl.handle.net/20.500.12542/1838",
        "title": title,
        "authors": ["Quispe Mamani, Ana"],
        "published": "2021-12-01T00:00:00Z",
        "summary": f"dc.title: {title}\ndc.description.abstract: Se contaron las nevadas\n"
        "de cada mes.\ndc.publisher: SENAMHI",
        **changes,
    }


def titles(*entries: dict[str, Any]) -> list[str]:
    papers = select_papers([], [], read_list(msgspec.json.encode(entries)))
    return [paper.title for paper in papers]


def test_a_document_of_the_list_becomes_a_study() -> None:
    body = msgspec.json.encode([entry("Frecuencia de nevadas")])

    (paper,) = select_papers([], [], read_list(body))

    assert paper.id == "PE_senamhi_1838"
    assert paper.abstract == "Se contaron las nevadas de cada mes."
    assert paper.year == 2021
    assert paper.authors[0].name == "Ana Quispe Mamani"
    assert paper.copies == ["https://hdl.handle.net/20.500.12542/1838"]


@pytest.mark.parametrize(
    "title",
    [
        "Perspectivas climáticas, periodo julio a setiembre 2022",
        "Monitoreo de la Capa de Ozono - Tercer Trimestre 2005",
        "Curso de agrometeorología de las zonas semiáridas",
        "Parte hidrológico diario del río Rímac",
        "Directorio de bibliotecas",
    ],
)
def test_leaves_out_forecasts_courses_and_other_subjects(title: str) -> None:
    assert titles(entry(title)) == []


def test_keeps_the_report_of_an_event_and_a_study_of_the_future() -> None:
    event = "Lluvia en Piura. Evento Extremo Nº 001-2019"
    future = "Perspectivas de cambios de la frontera agrícola del café y el clima"

    assert titles(entry(event), entry(future, handle="https://hdl.handle.net/1/2")) == [
        event,
        future,
    ]
