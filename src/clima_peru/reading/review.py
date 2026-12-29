"""Writes a sheet of findings for a specialist, who needs a spreadsheet and nothing else."""

import csv

from collections.abc import Sequence
from pathlib import Path

from clima_peru.finding_record import records_of
from clima_peru.paper import Paper
from clima_peru.reading.evaluation import drawn_findings
from clima_peru.reading.excerpts import passage_of
from clima_peru.reading.files import best_text
from clima_peru.reading.finding import Reading


SITE = "https://clima.rising.sh"
# From each source, full texts and abstracts.
FINDINGS_EACH = 50
READ_FROM = {"full": "texto completo", "abstract": "resumen"}

COLUMNS = (
    "Código",
    "Estudio",
    "Leído de",
    "Lo que dice la página",
    "Explicación",
    "Cifra",
    "Frase del estudio",
    "Texto alrededor de la frase",
    "Enlace al estudio",
    "Enlace a la página",
    "¿Es correcto? (sí, no, dudo)",
    "Qué falla (mensaje, explicación, cifra, lugar, frase, no es un resultado)",
    "Cómo lo dirías",
    "Comentario",
)
TO_FILL = [""] * 4


def write_review(
    papers: Sequence[Paper], texts: Path, readings: Sequence[Reading], sheet: Path
) -> None:
    """One finding in each row, as the site shows it, with what is needed to judge it."""
    by_id = {each.id: each for each in papers}
    shown = {record.id: record.finding for each in readings for record in records_of(each)}

    rows: list[list[str]] = []
    for each in drawn_findings(readings, FINDINGS_EACH):
        paper = by_id[each.study]
        text, source = best_text(paper, texts)
        finding = shown[each.id]
        # The meaning goes first: a cell that starts with a sign would be taken for a formula.
        figure = f"{finding.figure.meaning}: {finding.figure.value}" if finding.figure else ""
        rows.append(
            [
                each.id,
                f"{paper.title} ({paper.year})",
                READ_FROM[source],
                finding.message,
                finding.explanation,
                figure,
                finding.quote,
                passage_of(text, each.finding.quote),
                paper.url,
                f"{SITE}/estudios/{each.study}#{each.id}",
                *TO_FILL,
            ]
        )

    # Excel reads accents only when the file opens with this mark.
    with sheet.open("w", newline="", encoding="utf-8-sig") as file:
        csv.writer(file).writerows([COLUMNS, *rows])
    print(f"{len(rows)} findings to review in {sheet}")
