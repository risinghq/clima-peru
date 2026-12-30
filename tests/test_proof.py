"""What code refuses to publish, whatever a model wrote."""

from typing import Any

import msgspec
import pytest

from clima_peru.answering import proof as answer_proof
from clima_peru.answering.answer import Statement
from clima_peru.finding_record import records_of
from clima_peru.reading import proof
from clima_peru.reading.excerpts import passage_of
from clima_peru.reading.finding import Figure

from .conftest import GLACIER, GLACIER_ID, glacier_paper


TEXT = "Introducción. El área gla-\nciar se redujo 48% entre 2000 y 2020. La lluvia subió 1.6 mm."
PAPER = glacier_paper()


def fault_of(**changes: Any) -> str | None:
    return proof.fault(msgspec.structs.replace(GLACIER.findings[0], **changes), PAPER, TEXT)


def test_a_quote_broken_by_the_pdf_still_holds() -> None:
    assert fault_of() is None
    # PDFium marks a word split between lines with a control character.
    assert fault_of(quote="El área gla\x02ciar se redujo 48% entre 2000 y 2020.") is None


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"quote": "El área glaciar se duplicó entre los años 2000 y 2020."}, "not in the paper"),
        ({"quote": "se redujo 48%"}, "too short"),
        ({"quote": "El área gla\x1cciar se redujo 48% entre 2000 y 2020."}, "its PDF lost"),
        ({"figure": Figure("49 %", "reducción")}, "lacks 49"),
        ({"message": "El glaciar perdió 50 hectáreas."}, "lacks 50"),
        ({"explanation": "Lo midieron en 300 glaciares."}, "lacks 300"),
        ({"explanation": f"{GLACIER.findings[0].message} Importa."}, "repeats the message"),
    ],
)
def test_a_finding_the_paper_does_not_hold_or_that_repeats_itself_is_refused(
    changes: dict[str, Any], reason: str
) -> None:
    assert reason in (fault_of(**changes) or "")


def test_a_decimal_may_be_said_as_a_whole_number() -> None:
    quote = "entre 2000 y 2020. La lluvia subió 1.6 mm."

    assert fault_of(quote=quote, figure=None, message="La lluvia subió 2 milímetros.") is None


def test_the_passage_of_a_quote_is_not_that_of_another_that_opens_alike() -> None:
    opening = "La temperatura media anual de la cuenca"
    gap = "Otra cosa. " * 300
    text = f"{opening} es de 8 °C.{gap}{opening} subirá 2,4 °C hacia\n2050.{gap}"

    passage = passage_of(text, f"{opening} subirá 2,4 °C hacia 2050.")

    assert "2050" in passage
    assert "8 °C" not in passage


@pytest.mark.parametrize(
    ("statement", "reason"),
    [
        (Statement("El glaciar perdió 48 % de su área.", [GLACIER_ID]), None),
        (Statement("El glaciar perdió 60 % de su área.", [GLACIER_ID]), "lack 60"),
        (Statement("Perdió 3 718 435 950,94 toneladas.", [GLACIER_ID]), "say it rounded"),
        (Statement("El glaciar se achicó.", []), "cites nothing"),
        (Statement("El glaciar se achicó.", ["W9-1"]), "no finding W9-1"),
    ],
)
def test_a_statement_rests_on_the_findings_it_cites(
    statement: Statement, reason: str | None
) -> None:
    fault = answer_proof.fault(statement, {each.id: each for each in records_of(GLACIER)})

    assert fault is None if reason is None else reason in (fault or "")
