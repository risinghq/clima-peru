"""The open data as it stands: a correction by hand must not break it."""

from pathlib import Path

from clima_peru.answering.proof import fault
from clima_peru.answering.questions import QUESTIONS
from clima_peru.answering.themes import THEMES
from clima_peru.answering.write import load_answers
from clima_peru.finding_record import records_of
from clima_peru.labels import REGIONS, TOPICS
from clima_peru.reading.library import load_readings


ROOT = Path(__file__).parent.parent


def test_every_finding_has_known_labels() -> None:
    for reading in load_readings(ROOT / "readings"):
        for finding in reading.findings:
            assert set(finding.topics) <= set(TOPICS), reading.study.id
            assert set(finding.regions) <= set(REGIONS), reading.study.id


def test_every_question_has_one_theme() -> None:
    themed = [slug for slugs in THEMES.values() for slug in slugs]

    assert sorted(themed) == sorted(each.slug for each in QUESTIONS)


def test_every_statement_of_an_answer_rests_on_published_findings() -> None:
    readings = load_readings(ROOT / "readings")
    findings = {record.id: record for each in readings for record in records_of(each)}

    faults = [
        f"{answer.slug}: {reason}"
        for answer in load_answers(ROOT / "answers")
        for statement in answer.statements()
        if (reason := fault(statement, findings))
    ]
    assert faults == []
