"""What a specialist gets to judge the findings."""

import csv

from pathlib import Path

from clima_peru.finding_record import records_of
from clima_peru.reading.review import write_review

from .conftest import GLACIER, glacier_paper


def test_a_specialist_sees_each_finding_with_the_text_that_decides(tmp_path: Path) -> None:
    (finding,) = GLACIER.findings
    text = f"Los glaciares pierden hielo. {finding.quote} El resto se midió en campo."
    (tmp_path / f"{GLACIER.study.id}.txt").write_text(text)

    sheet = tmp_path / "revision.csv"
    write_review([glacier_paper()], tmp_path, [GLACIER], sheet)

    with sheet.open(newline="", encoding="utf-8-sig") as file:
        (row,) = csv.DictReader(file)
    (record,) = records_of(GLACIER)
    assert row["Lo que dice la página"] == finding.message
    assert row["Cifra"] == "reducción del área glaciar: 48 %"
    assert "El resto se midió en campo." in row["Texto alrededor de la frase"]
    assert row["Enlace a la página"].endswith(f"/estudios/{GLACIER.study.id}#{record.id}")
    assert row["¿Es correcto? (sí, no, dudo)"] == ""
