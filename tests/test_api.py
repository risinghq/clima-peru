import csv
import io
import json
import re

from pathlib import Path

import pytest

from httpx2 import Client
from jsonschema import Draft202012Validator, validate

from .conftest import DENGUE_ID, GLACIER_ID, POTATO_ID, STYLES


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


# An unpinned script left this page blank when its publisher changed the format.
def test_the_reference_page_pins_its_script() -> None:
    page = (DOCS / "docs.html").read_text()
    assert re.search(r'src="https://[^"]+@\d+\.\d+\.\d+"', page)


def test_every_answer_is_as_the_reference_says(client: Client) -> None:
    document = json.loads((DOCS / "docs" / "openapi.json").read_text())
    # A field that the document does not name is as wrong as one that is missing.
    for schema in document["components"]["schemas"].values():
        schema["additionalProperties"] = False

    answers = {
        "/api/findings": {200: "/api/findings", 400: "/api/findings?page=0"},
        "/api/findings/export": {
            200: "/api/findings/export?format=ris",
            400: "/api/findings/export?format=pdf",
        },
        "/api/studies/{study_id}": {200: "/api/studies/W1", 404: "/api/studies/W999"},
        "/api/studies/{study_id}/cite": {
            200: "/api/studies/W1/cite",
            400: "/api/studies/W1/cite?format=csv",
            404: "/api/studies/W999/cite",
        },
        "/api/questions/{slug}": {
            200: "/api/questions/agua-de-los-glaciares",
            404: "/api/questions/nada",
        },
        "/api/overview": {200: "/api/overview"},
        "/api/evidence": {200: "/api/evidence"},
    }
    documented = {
        path: {int(status) for status in methods["get"]["responses"]}
        for path, methods in document["paths"].items()
    }
    assert documented == {path: set(statuses) for path, statuses in answers.items()}

    for path, statuses in answers.items():
        for status, address in statuses.items():
            answer = client.get(address)
            assert answer.status_code == status, address

            described = document["paths"][path]["get"]["responses"][str(status)]
            if "$ref" in described:
                described = document["components"]["responses"][described["$ref"].split("/")[-1]]
            media_type = answer.headers["content-type"].partition(";")[0]
            schema = described["content"][media_type]["schema"] | {
                "components": document["components"]
            }
            body = answer.json() if media_type == "application/json" else answer.text
            validate(body, schema, cls=Draft202012Validator)


def test_the_evidence_counts_topics_by_region_and_names_what_is_missing(client: Client) -> None:
    body = client.get("/api/evidence").json()

    assert body["regions"]["puno"] == {"agricultura": 1, "agua": 1}
    assert body["topics"]["agua"] == 2
    assert [(each["theme"], each["text"]) for each in body["missing"]] == [
        ("agua", "Nadie midió el espesor del hielo.")
    ]


def test_each_page_has_its_own_name_and_the_site_has_no_others(client: Client) -> None:
    names = {
        "/": "Qué sabe la ciencia del clima del Perú",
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


def test_a_page_comes_with_its_words_and_asks_for_its_own_code(client: Client) -> None:
    study = client.get("/estudios/W1").text
    search = client.get("/hallazgos?zona=costa,nieve").text

    body = study.partition('<div id="app">')[2]
    assert "Se recomienda medir el espesor del hielo en estudios futuros." in body
    for styles in STYLES.values():
        assert study.count(f"<style>{styles}</style>") == 1
    assert not re.search(r'rel="stylesheet"(?![^>]* disabled)', study)
    assert re.search(r'rel="modulepreload" href="/assets/study.js"', study)

    listed = [each in search for each in ("Retroceso glaciar", "dengue in Piura", "Potato yields")]
    assert listed == [True, True, False]


def test_an_answer_is_kept_unless_the_model_was_away(client: Client) -> None:
    def kept(address: str) -> str | None:
        return client.get(address).headers.get("cloudflare-cdn-cache-control")

    for address in ("/api/findings?q=papa", "/hallazgos?q=papa", "/api/studies/W1", "/metodo"):
        assert kept(address) == "public, max-age=86400", address

    # The sample model fails on this word, so the answer lacks what is near in meaning.
    for address in ("/api/findings?q=Altiplano", "/hallazgos?q=Altiplano", "/api/studies/W999"):
        assert kept(address) is None, address


def test_a_site_page_answers_head_without_a_body(client: Client) -> None:
    answer = client.head("/hallazgos")

    assert answer.status_code == 200
    assert answer.content == b""
