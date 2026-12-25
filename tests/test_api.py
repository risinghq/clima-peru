import pytest

from litestar import Litestar
from litestar.testing import TestClient


Client = TestClient[Litestar]


def ids(client: Client, address: str) -> list[str]:
    response = client.get(f"/api/papers{address}")
    assert response.status_code == 200, response.text
    return [paper["id"] for paper in response.json()["papers"]]


def test_no_question_lists_every_paper_newest_first(client: Client) -> None:
    assert ids(client, "") == ["W2", "W3", "W1"]


def test_a_spanish_question_finds_an_english_paper_by_meaning(client: Client) -> None:
    assert ids(client, "?q=papa") == ["W3"]


@pytest.mark.parametrize("question", ["ana quispe", "Quíspe", "puno"])
def test_words_find_what_meaning_misses(client: Client, question: str) -> None:
    assert "W3" in ids(client, f"?q={question}")


def test_a_word_does_not_match_a_longer_word(client: Client) -> None:
    assert ids(client, "?q=pun") == []


@pytest.mark.parametrize("question", ["fútbol", '"', "NEAR(", "a* OR b", "¿?"])
def test_a_question_with_no_answer_is_empty_not_an_error(client: Client, question: str) -> None:
    response = client.get("/api/papers", params={"q": question})

    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_values_of_one_facet_widen_and_facets_narrow(client: Client) -> None:
    assert ids(client, "?topic=salud&topic=agua") == ["W2", "W3", "W1"]
    assert ids(client, "?topic=agua&approach=adaptacion") == ["W3"]


def test_a_facet_counts_what_choosing_another_value_would_show(client: Client) -> None:
    facets = client.get("/api/papers?topic=salud").json()["facets"]

    assert facets["topics"] == {"salud": 1, "agua": 2, "glaciares": 1, "agricultura": 1}
    assert facets["regions"] == {"piura": 1}


def test_years_and_open_access_filter(client: Client) -> None:
    assert ids(client, "?year_from=2020&year_to=2022") == ["W3"]
    assert ids(client, "?open_only=true") == ["W3", "W1"]


@pytest.mark.parametrize(
    ("sort", "expected"),
    [("oldest", ["W1", "W3", "W2"]), ("cited", ["W3", "W1", "W2"])],
)
def test_sorts(client: Client, sort: str, expected: list[str]) -> None:
    assert ids(client, f"?sort={sort}") == expected


@pytest.mark.parametrize("address", ["?page=0", "?sort=random", "?year_from=abc"])
def test_a_wrong_value_is_refused(client: Client, address: str) -> None:
    assert client.get(f"/api/papers{address}").status_code == 400


def test_a_page_past_the_end_is_empty(client: Client) -> None:
    body = client.get("/api/papers?page=9").json()

    assert (body["total"], body["pages"], body["papers"]) == (3, 1, [])


def test_a_paper_comes_with_others_near_it(client: Client) -> None:
    body = client.get("/api/papers/W1").json()

    assert body["paper"]["authors"] == [{"name": "Ana Quispe", "institutions": ["INAIGEM"]}]
    assert {paper["id"] for paper in body["related"]} == {"W2", "W3"}


def test_an_unknown_paper_is_a_404(client: Client) -> None:
    assert client.get("/api/papers/W999").status_code == 404


def test_the_overview_counts_the_corpus(client: Client) -> None:
    body = client.get("/api/overview").json()

    assert (body["papers"], body["open_papers"], body["institutions"]) == (3, 2, 3)
    assert (body["first_year"], body["last_year"]) == (2019, 2023)


def test_site_addresses_open_the_page_and_others_do_not(client: Client) -> None:
    for address in ("/", "/estudios", "/estudios/W1", "/metodo"):
        assert "Clima Perú" in client.get(address).text

    assert client.get("/nada").status_code == 404
    assert "immutable" in client.get("/assets/app.js").headers["cache-control"]


def test_a_site_page_answers_head_without_a_body(client: Client) -> None:
    answer = client.head("/estudios")

    assert answer.status_code == 200
    assert answer.content == b""


def test_the_overview_counts_papers_by_year(client: Client) -> None:
    assert client.get("/api/overview").json()["years"] == {"2019": 1, "2021": 1, "2023": 1}
