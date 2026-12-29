"""The open data as it stands: a correction by hand must not break it."""

import re
import subprocess

from pathlib import Path

import msgspec

from clima_peru.answering.proof import fault
from clima_peru.answering.questions import QUESTIONS
from clima_peru.answering.themes import THEMES
from clima_peru.answering.write import load_answers
from clima_peru.finding_record import records_of
from clima_peru.labels import REGIONS, TOPICS
from clima_peru.reading.files import load_readings
from clima_peru.reading.proof import BROKEN_LETTER


ROOT = Path(__file__).parent.parent
# Names such as RCP 4.5 keep their point, so only a number with a unit counts.
ENGLISH_DECIMAL = re.compile(r"\d\.\d+ ?(?:%|°C|mm|km|kg|ha\b|hect|m³|toneladas)")


def test_every_finding_has_known_labels() -> None:
    for reading in load_readings(ROOT / "readings"):
        for finding in reading.findings:
            assert set(finding.topics) <= set(TOPICS), reading.study.id
            assert set(finding.regions) <= set(REGIONS), reading.study.id


def test_the_site_has_a_spanish_name_for_every_label() -> None:
    script = "console.log(JSON.stringify(await import('./src/labels.ts')))"
    printed = subprocess.run(
        ["bun", "-e", script], cwd=ROOT / "web", check=True, capture_output=True
    ).stdout
    names = msgspec.json.decode(printed, type=dict[str, dict[str, str]])

    published = {reading.study.kind for reading in load_readings(ROOT / "readings")}
    assert published <= set(names["STUDY_KINDS"])
    assert set(TOPICS) == set(names["TOPICS"])
    assert set(REGIONS) == set(names["REGIONS"])


def test_every_number_with_a_unit_is_written_in_spanish() -> None:
    faults = [
        f"{record.id}: {found[0]}"
        for reading in load_readings(ROOT / "readings")
        for record in records_of(reading)
        for text in (record.finding.message, record.finding.explanation)
        if (found := ENGLISH_DECIMAL.search(text))
    ]
    assert faults == []


def test_nothing_published_shows_a_broken_letter() -> None:
    shown = {
        reading.study.id: [
            reading.study.title,
            reading.limits or "",
            *(author.name for author in reading.study.authors),
            *(
                text
                for passage in (reading.method, *reading.recommendations)
                if passage
                for text in (passage.text, passage.quote)
            ),
            *(
                text
                for record in records_of(reading)
                for text in (
                    record.finding.message,
                    record.finding.explanation,
                    record.finding.quote,
                )
            ),
        ]
        for reading in load_readings(ROOT / "readings")
    }
    broken = {
        study: found[0]
        for study, texts in shown.items()
        if (found := BROKEN_LETTER.search(" ".join(texts)))
    }
    assert broken == {}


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
