import csv
import io
import json
import re

from pathlib import Path

import pytest

from httpx2 import Client

from .conftest import DENGUE_ID, GLACIER_ID, POTATO_ID


DOCS = Path(__file__).parent.parent / "web" / "public" / "api"


def studies(client: Client, address: str) -> list[str]:
    """The studies whose findings an address lists, in order."""
    response = client.get(f"/api/findings{address}")
    assert response.status_code == 200, response.text
    return [each["study_id"] for each in response.json()["findings"]]


def test_no_question_lists_every_finding_most_telling_first(client: Client) -> None:
    assert studies(client, "") == ["W1", "W3", "W2"]
    assert studies(client, "?sort=newest") == ["W2", "W3", "W1"]


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("potato", "W3"),
        ("Quíspe", "W1"),
        ("puno", "W3"),
        ("Piura", "W2"),
        ("¿Qué pasará con los glaciares del Perú?", "W1"),
    ],
)
def test_a_question_finds_by_meaning_by_word_and_by_place(
    client: Client, question: str, expected: str
) -> None:
    assert expected in studies(client, f"?q={question}")


@pytest.mark.parametrize("question", ["pun", "fútbol", '"', "NEAR(", "a* OR b", "¿?"])
def test_a_question_with_no_answer_is_empty_not_an_error(client: Client, question: str) -> None:
    response = client.get("/api/findings", params={"q": question})

    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_words_still_find_when_the_model_is_away(client: Client) -> None:
    assert studies(client, "?q=Altiplano") == ["W3"]


def test_values_of_one_facet_widen_and_facets_narrow(client: Client) -> None:
    assert studies(client, "?zone=costa&zone=nieve") == ["W1", "W2"]
    assert studies(client, "?topic=agua&kind=proyectado") == ["W3"]
    assert studies(client, "?publication=article&since=2020&until=2021") == ["W3"]


@pytest.mark.parametrize(
    ("author", "expected"),
    [
        ("Quíspe, ANA", ["W1", "W3"]),
        ("quis", ["W1", "W3"]),
        ("uispe", []),
        # Both words belong to one person, not to two authors.
        ("Ana Rojas", []),
    ],
)
def test_an_author_is_found_by_the_words_of_the_name(
    client: Client, author: str, expected: list[str]
) -> None:
    assert studies(client, f"?author={author}") == expected


def test_an_author_narrows_the_counts_and_the_download(client: Client) -> None:
    body = client.get("/api/findings?author=quispe").json()
    download = client.get("/api/findings/export?format=ris&author=rojas").text

    assert (body["total"], body["studies"]) == (2, 2)
    assert body["facets"]["regions"] == {"ancash": 1, "puno": 1}
    assert re.findall("AU  - (.*)", download) == ["Luis Rojas"]


def test_a_finding_is_found_by_the_response_it_informs(client: Client) -> None:
    assert studies(client, "?response=adaptacion") == ["W3"]
    assert studies(client, "?response=mitigacion") == []


def test_a_facet_counts_what_choosing_another_value_would_show(client: Client) -> None:
    facets = client.get("/api/findings?zone=costa").json()["facets"]

    assert facets["zones"] == {"costa": 1, "nieve": 1, "puna": 1, "valles": 1}
    assert facets["regions"] == {"piura": 1}


def test_a_search_downloads_whole_as_a_table(client: Client) -> None:
    response = client.get("/api/findings/export?topic=agua")
    rows = list(csv.DictReader(io.StringIO(response.text.removeprefix("\ufeff"))))

    assert response.headers["content-disposition"] == 'attachment; filename="clima-peru.csv"'
    assert [each["id"] for each in rows] == [GLACIER_ID, POTATO_ID]
    assert (rows[1]["cifra"], rows[1]["respuesta"]) == ("20 %", "adaptacion")
    assert rows[0]["recomendaciones"] == "Medir el espesor del hielo."


def test_a_download_can_stop_after_its_first_findings(client: Client) -> None:
    text = client.get("/api/findings/export?topic=agua&limit=1").text
    rows = list(csv.DictReader(io.StringIO(text.removeprefix("\ufeff"))))

    assert [each["id"] for each in rows] == [GLACIER_ID]


def test_a_study_is_cited_once_in_each_format(client: Client) -> None:
    whole = client.get("/api/findings/export?format=ris&zone=puna&zone=valles").text
    one = client.get("/api/studies/W3/cite?format=bib").text

    assert whole.count("TY  - JOUR") == 1
    assert "AU  - Ana Quispe\n" in whole
    assert one.startswith("@article{quispe2021W3,")
    assert "title = {{Potato yields in a warmer Puno}}" in one


@pytest.mark.parametrize(
    "address", ["?page=0", "?sort=random", "/export?format=pdf", "?since=ayer"]
)
def test_a_wrong_value_is_refused(client: Client, address: str) -> None:
    assert client.get(f"/api/findings{address}").status_code == 400


def test_a_page_past_the_end_is_empty(client: Client) -> None:
    body = client.get("/api/findings?page=9").json()

    assert (body["total"], body["pages"], body["findings"]) == (3, 1, [])


def test_a_study_comes_with_its_findings_limits_and_the_answers_that_cite_it(
    client: Client,
) -> None:
    body = client.get("/api/studies/W1").json()

    assert body["study"]["authors"] == [{"name": "Ana Quispe", "institutions": ["INAIGEM"]}]
    assert body["limits"] == "No midieron el espesor del hielo."
    assert body["method"]["text"] == "Compararon imágenes de satélite de 2000 y 2020."
    assert [each["text"] for each in body["recommendations"]] == ["Medir el espesor del hielo."]
    assert [each["id"] for each in body["findings"]] == [GLACIER_ID]
    assert [each["slug"] for each in body["findings"][0]["questions"]] == ["agua-de-los-glaciares"]
    assert {each["id"] for each in body["related"]} == {DENGUE_ID, POTATO_ID}


def test_an_answer_comes_with_every_finding_it_cites(client: Client) -> None:
    body = client.get("/api/questions/agua-de-los-glaciares").json()

    assert body["answer"]["short"]["findings"] == [GLACIER_ID, POTATO_ID]
    assert set(body["findings"]) == {GLACIER_ID, POTATO_ID}
    # The only question of the collection is not related to itself.
    assert (body["theme"], body["related"]) == ("agua", [])


@pytest.mark.parametrize("address", ["studies/W999", "questions/nada"])
def test_an_unknown_name_is_a_404(client: Client, address: str) -> None:
    assert client.get(f"/api/{address}").status_code == 404


def test_the_overview_counts_the_collection(client: Client) -> None:
    body = client.get("/api/overview").json()

    assert (body["studies"], body["full_texts"], body["findings"]) == (3, 1, 3)
    assert (body["first_year"], body["last_year"]) == (2019, 2023)
    assert body["zones"] == {"costa": 1, "nieve": 1, "puna": 1, "valles": 1}
    assert [each["studies"] for each in body["questions"]] == [2]


def test_the_api_documents_itself_with_a_pinned_reference(client: Client) -> None:
    page = (DOCS / "docs.html").read_text()
    paths = json.loads((DOCS / "docs" / "openapi.json").read_text())["paths"]

    # An unpinned script left this page blank when its publisher changed the format.
    assert re.search(r'src="https://[^"]+@\d+\.\d+\.\d+"', page)
    assert all(each["get"]["description"] for each in paths.values())
    for path in paths:
        address = path.format(study_id="W1", slug="agua-de-los-glaciares")
        assert client.get(address).status_code == 200, address


def test_the_evidence_counts_topics_by_region_and_names_what_is_missing(client: Client) -> None:
    body = client.get("/api/evidence").json()

    assert body["regions"]["puno"] == {"agricultura": 1, "agua": 1}
    assert body["topics"]["agua"] == 2
    assert [(each["theme"], each["text"]) for each in body["missing"]] == [
        ("agua", "Nadie midió el espesor del hielo.")
    ]


def test_each_page_has_its_own_name_and_the_site_has_no_others(client: Client) -> None:
    names = {
        "/": "Qué sabe la ciencia",
        "/hallazgos": "Hallazgos",
        "/preguntas": "Preguntas",
        "/preguntas/agua-de-los-glaciares": "¿Qué pasará con el agua?",
        "/estudios/W1": "Retroceso glaciar en la Cordillera Blanca",
        "/vacios": "Lo que falta investigar",
        "/datos/": "Datos abiertos",
        "/metodo": "Cómo se hizo",
    }
    for address, name in names.items():
        page = client.get(address)
        assert (page.status_code, f"<title>{name} | rising.sh</title>" in page.text) == (200, True)

    for address in ("/nada", "/estudios/W999", "/preguntas/nada", "/assets/old.js"):
        assert client.get(address).status_code == 404


def test_a_page_asks_at_once_for_the_code_and_the_data_it_needs(client: Client) -> None:
    study = client.get("/estudios/W1").text
    search = client.get("/hallazgos?zona=costa,nieve&q=agua").text

    assert re.findall(r'"modulepreload" crossorigin href="([^"]+)"', study) == [
        "/assets/study.js",
        "/assets/quote.js",
    ]
    assert '<link rel="stylesheet" crossorigin href="/assets/study.css">' in study
    assert 'as="fetch" crossorigin href="/api/studies/W1"' in study
    assert "/api/findings?q=agua&amp;zone=costa&amp;zone=nieve&amp;page=1" in search


def test_a_site_page_answers_head_without_a_body(client: Client) -> None:
    answer = client.head("/hallazgos")

    assert answer.status_code == 200
    assert answer.content == b""
