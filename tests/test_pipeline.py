"""How a study goes from its text to published findings, with only the model replaced."""

from collections.abc import Callable, Iterable, Sequence
from pathlib import Path

import msgspec
import pytest

from clima_peru.jobs import FAILED_IN_A_ROW
from clima_peru.paper import Paper
from clima_peru.reading import instructions
from clima_peru.reading.codex import ModelError, QuotaError, Reply
from clima_peru.reading.excerpts import SECTION
from clima_peru.reading.files import load_readings, write_reading
from clima_peru.reading.finding import CheckedFinding, Finding, Reading, Source
from clima_peru.reading.library import read_studies
from clima_peru.reading.memory import Memory

from .conftest import GLACIER, glacier_paper


type Answer = dict[str, object]

STEPS = {
    instructions.INTERPRET: "read",
    instructions.INTERPRET_MANY: "read together",
    instructions.JUDGE: "judge",
    instructions.EXPLAIN: "explain",
    instructions.CHECK: "check",
}
NOTHING_SAID: Answer = {"method": None, "recommendations": [], "limits": None}

ICE = msgspec.convert(
    {name: getattr(GLACIER.findings[0], name) for name in Finding.__struct_fields__}, Finding
)
RAIN = msgspec.structs.replace(
    ICE,
    message="La lluvia de la cuenca bajó una quinta parte.",
    explanation="Compararon los registros diarios de nueve estaciones de la cuenca alta.",
    quote="La precipitación anual de la cuenca, en nueve estaciones, disminuyó 20%.",
    figure=None,
)
FILLER = "En esta parte se describe el equipo de medición y su mantenimiento. "


class Models:
    """Answers each step as a test decides, and keeps what it was asked."""

    def __init__(self) -> None:
        self.asked: list[str] = []
        self.questions: dict[str, list[str]] = {step: [] for step in STEPS.values()}
        self.answers: dict[str, Callable[[str], Answer]] = {
            "read": lambda question: {"findings": quoted_in(question)},
            "read together": studies,
            "judge": lambda question: verdicts(question, dropped=()),
            "check": lambda question: corrections(question, better={}),
        }

    def ask(self, _model: str, _effort: str, told: str, question: str, _schema: bytes) -> Reply:
        step = STEPS[told]
        self.asked.append(step)
        self.questions[step].append(question)
        return Reply(msgspec.json.encode(self.answers[step](question)).decode(), 1, 1)


def quoted_in(question: str) -> list[Finding]:
    return [each for each in (ICE, RAIN) if each.quote in question]


def studies(question: str) -> Answer:
    """What each abstract of the question tells, under its number."""
    _, *abstracts = question.split("## Estudio ")
    return {
        "studies": [
            {"number": number, "findings": quoted_in(each)}
            for number, each in enumerate(abstracts, start=1)
        ]
    }


def verdicts(question: str, dropped: Iterable[Finding]) -> Answer:
    return {
        "verdicts": [
            {
                "decision": "descartar" if each in dropped else "publicar",
                "reason": "repetido" if each in dropped else "",
                "message": each.message,
                "explanation": each.explanation,
                "interest": 3,
            }
            for each in listed_in(question)
        ]
    }


def corrections(question: str, better: dict[str, str]) -> Answer:
    """The explanations as they were, but for those of the messages in `better`."""
    return {
        "corrections": [
            {
                "errors": ["El estudio no lo dice."] if each.message in better else [],
                "explanation": better.get(each.message, each.explanation),
                "responses": ["mitigacion"],
            }
            for each in listed_in(question)
        ],
        **NOTHING_SAID,
    }


def listed_in(question: str) -> list[Finding]:
    return [each for each in (ICE, RAIN) if f"message: {each.message}" in question]


def published(finding: Finding) -> CheckedFinding:
    fields = {name: getattr(finding, name) for name in Finding.__struct_fields__}
    return CheckedFinding(**fields, interest=3, responses=["mitigacion"])


def with_id(study: str, abstract: str = "") -> Paper:
    return msgspec.structs.replace(glacier_paper(abstract), id=study)


class Library:
    """One study with its text and its reading, in a folder."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.readings = folder / "readings"
        self.readings.mkdir()
        self.paper = glacier_paper()

    def holds(self, text: str, abstract: str = "") -> None:
        self.paper = glacier_paper(abstract)
        (self.folder / f"{self.paper.id}.txt").write_text(text)

    def read(self) -> int:
        return self.read_all([self.paper])

    def read_all(self, papers: Sequence[Paper]) -> int:
        memory = Memory(self.folder / "asked")
        return read_studies(papers, self.folder, self.readings, memory)

    @property
    def reading(self) -> Reading:
        (reading,) = load_readings(self.readings)
        return reading


@pytest.fixture
def models(monkeypatch: pytest.MonkeyPatch) -> Models:
    models = Models()
    monkeypatch.setattr("clima_peru.reading.codex.ask", models.ask)
    return models


@pytest.fixture
def library(tmp_path: Path) -> Library:
    return Library(tmp_path)


def test_a_study_goes_through_every_step_once(library: Library, models: Models) -> None:
    library.holds(f"{ICE.quote} {RAIN.quote}")

    assert library.read() == 0
    assert library.reading.findings == [published(ICE), published(RAIN)]
    assert models.asked == ["read", "judge", "check"]

    library.read()
    assert len(models.asked) == 3


def test_what_a_model_answered_is_not_asked_again_and_a_new_text_is(
    library: Library, models: Models
) -> None:
    library.holds(ICE.quote)
    library.read()

    (library.readings / f"{library.paper.id}.json").unlink()
    library.read()
    assert library.reading.findings == [published(ICE)]
    assert len(models.asked) == 3

    library.holds(f"{ICE.quote} {RAIN.quote}")
    library.read()
    assert library.reading.findings == [published(ICE), published(RAIN)]
    assert models.asked[3:] == ["read", "judge", "check"]


@pytest.mark.parametrize(
    ("read_from", "text", "expected"),
    [("full", "", None), ("abstract", ICE.quote, "full"), (None, "", "abstract")],
)
def test_a_study_is_read_from_the_best_text_and_never_again_from_less(
    library: Library,
    models: Models,
    read_from: Source | None,
    text: str,
    expected: Source | None,
) -> None:
    abstract = f"{RAIN.quote} {FILLER * 10}"
    library.holds(text, abstract)
    if read_from:
        write_reading(library.readings, msgspec.structs.replace(GLACIER, source=read_from))

    library.read()

    if expected is None:
        assert models.asked == []
        assert library.reading == GLACIER
    else:
        assert library.reading.source == expected
        # The abstract holds the main results, so it is read along with the full text.
        (question,) = models.questions["read"] + models.questions["read together"]
        assert abstract in question
        assert text in question


def test_an_earlier_finding_stays_while_the_text_proves_it(
    library: Library, models: Models
) -> None:
    (good,) = GLACIER.findings
    gone = msgspec.structs.replace(good, quote="Esta oración ya no está en el texto del estudio.")
    write_reading(library.readings, msgspec.structs.replace(GLACIER, findings=[good, gone]))
    library.holds(ICE.quote)
    models.answers["read"] = lambda _: {"findings": []}

    library.read()

    assert library.reading.findings == [published(ICE)]
    assert any("not in the paper" in each.outcome for each in library.reading.changes)


def test_what_the_judge_drops_is_not_published_and_is_on_record(
    library: Library, models: Models
) -> None:
    library.holds(f"{ICE.quote} {RAIN.quote}")
    models.answers["judge"] = lambda question: verdicts(question, dropped=[ICE])

    library.read()

    assert library.reading.findings == [published(RAIN)]
    assert [each.wrote for each in library.reading.changes] == [ICE.message]


def test_a_study_that_tells_nothing_is_not_asked_more(library: Library, models: Models) -> None:
    library.holds(FILLER)

    for _ in range(2):
        library.read()

    assert library.reading.findings == []
    assert models.asked == ["read"]


def test_a_finding_in_the_middle_of_a_long_study_reaches_every_step(
    library: Library, models: Models
) -> None:
    half = FILLER * (2 * SECTION // len(FILLER))
    library.holds(f"{half}{RAIN.quote} {half}")

    library.read()

    assert [each.message for each in library.reading.findings] == [RAIN.message]
    assert all(len(each) < 1.1 * SECTION for each in models.questions["read"])
    (question,) = models.questions["check"]
    assert RAIN.quote in question.partition("Estudio")[2]
    assert len(question) < SECTION


def test_a_correction_adds_no_number_the_study_lacks(library: Library, models: Models) -> None:
    library.holds(f"{ICE.quote} {RAIN.quote}")
    supported = "Compararon imágenes de satélite tomadas en distintos años de la serie."
    better = {ICE.message: supported, RAIN.message: "Compararon 7777 estaciones de la cuenca."}
    models.answers["check"] = lambda question: corrections(question, better)

    library.read()

    said = [each.explanation for each in library.reading.findings]
    assert said == [supported, RAIN.explanation]


def test_a_miscopied_method_is_asked_again_and_unproven_advice_is_dropped(
    library: Library, models: Models
) -> None:
    method, (advice,) = GLACIER.method, GLACIER.recommendations
    assert method
    library.holds(f"{ICE.quote} {method.quote} {advice.quote}")
    miscopied = msgspec.structs.replace(method, quote=f"{method.quote} x")
    invented = msgspec.structs.replace(advice, text="Medir el hielo de 7777 glaciares.")
    answers: list[Answer] = [
        {"method": miscopied, "recommendations": [advice, invented], "limits": None},
        {"method": method, "recommendations": [], "limits": None},
    ]
    models.answers["check"] = lambda question: corrections(question, better={}) | answers.pop(0)

    library.read()

    assert library.reading.method == method
    assert library.reading.recommendations == [advice]


def test_abstracts_are_read_together_and_each_keeps_its_own_findings(
    library: Library, models: Models
) -> None:
    said = {"W1": ICE, "W2": RAIN, "W3": None}
    papers = [
        with_id(each, f"{FILLER * 10} {finding.quote if finding else ''}")
        for each, finding in said.items()
    ]

    assert library.read_all(papers) == 0

    assert models.asked.count("read together") == 1
    assert {each.study.id: each.findings for each in load_readings(library.readings)} == {
        "W1": [published(ICE)],
        "W2": [published(RAIN)],
        "W3": [],
    }


def test_abstracts_answered_out_of_order_are_left_for_the_next_run(
    library: Library, models: Models
) -> None:
    papers = [with_id(each, f"{FILLER * 10} {ICE.quote}") for each in ("W1", "W2")]
    models.answers["read together"] = lambda _: {
        "studies": [{"number": number, "findings": []} for number in (2, 1)]
    }

    assert library.read_all(papers) == 2
    assert load_readings(library.readings) == []


def test_a_model_that_keeps_failing_stops_the_run(
    library: Library, models: Models, capsys: pytest.CaptureFixture[str]
) -> None:
    papers = [with_id(f"W{number}") for number in range(100)]
    for each in papers:
        (library.folder / f"{each.id}.txt").write_text(ICE.quote)

    def fail(_: str) -> Answer:
        message = "the model did not answer"
        raise ModelError(message)

    models.answers["read"] = fail

    assert library.read_all(papers) == len(papers)
    printed = capsys.readouterr().out
    assert printed.count(" failed: ") == FAILED_IN_A_ROW
    assert f"stopping, {FAILED_IN_A_ROW} failed in a row" in printed


def test_a_run_without_quota_says_so_and_the_next_one_goes_on_from_there(
    library: Library, models: Models, capsys: pytest.CaptureFixture[str]
) -> None:
    library.holds(ICE.quote)
    check = models.answers["check"]

    def refuse(_: str) -> Answer:
        message = "You've hit your usage limit"
        raise QuotaError(message)

    models.answers["check"] = refuse
    assert library.read() == 1
    assert "no quota left" in capsys.readouterr().out

    models.answers["check"] = check
    assert library.read() == 0
    assert models.asked == ["read", "judge", "check", "check"]
