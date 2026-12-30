"""Proves that a statement rests on the findings it cites."""

import re

from collections.abc import Mapping

from clima_peru.answering.answer import Statement
from clima_peru.finding_record import FindingRecord
from clima_peru.numbers import numbers_in, rounded_in


# Millions with decimals, as a study prints what its spreadsheet gave.
TOO_EXACT = re.compile(r"\d{1,3}(?:\s\d{3}){2,},\d+")


def fault(statement: Statement, findings: Mapping[str, FindingRecord]) -> str | None:
    """Why the statement cannot be published, or None when it holds."""
    if not statement.findings:
        return "it cites nothing"

    unknown = [each for each in statement.findings if each not in findings]
    if unknown:
        return f"there is no finding {', '.join(unknown)}"

    if exact := TOO_EXACT.search(statement.text):
        return f"no one can read {exact.group()}: say it rounded, in words"

    cited = " ".join(_text_of(findings[each]) for each in statement.findings)
    invented = numbers_in(statement.text) - numbers_in(cited) - rounded_in(cited)
    if invented:
        return f"the findings lack {', '.join(sorted(invented))}"
    return None


def _text_of(record: FindingRecord) -> str:
    finding = record.finding
    figure = f"{finding.figure.value} {finding.figure.meaning}" if finding.figure else ""
    parts = (finding.message, finding.explanation, figure, finding.period or "", finding.quote)
    return " ".join(parts)
