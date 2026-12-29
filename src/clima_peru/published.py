"""Shapes what the site shows from the readings and the answers."""

from collections import Counter, defaultdict
from collections.abc import Sequence

import msgspec

from clima_peru.answering.answer import Answer, Statement
from clima_peru.answering.themes import THEME_OF, THEMES
from clima_peru.finding_record import FindingRecord, records_of, with_plain_passages
from clima_peru.paper import Study
from clima_peru.reading.finding import CheckedFinding, Passage, Reading, Source
from clima_peru.vectors import Vectors, nearest, similarities


RELATED = 4


class FindingCard(msgspec.Struct, frozen=True):
    """A finding with what a reader needs to know of its study."""

    id: str
    finding: CheckedFinding
    study_id: str
    title: str
    year: int
    authors: str
    # The kind of publication, and the journal, university or event behind it.
    publication: str
    venue: str | None
    source: Source


class QuestionLink(msgspec.Struct, frozen=True):
    """A question, and how much evidence its answer rests on."""

    slug: str
    theme: str
    question: str
    short: str
    # The studies behind the answer, and how many of them were read whole.
    studies: int
    full_texts: int
    first_year: int
    last_year: int
    # How many points the studies disagree on.
    disputed: int


class StudyFinding(msgspec.Struct, frozen=True):
    id: str
    finding: CheckedFinding
    questions: list[QuestionLink]


class StudyDetail(msgspec.Struct, frozen=True):
    study: Study
    source: Source
    date: str
    # How the study was made and what its authors advise, each with the sentence that says so.
    method: Passage | None
    recommendations: list[Passage]
    limits: str | None
    findings: list[StudyFinding]
    related: list[FindingCard]


class AnswerDetail(msgspec.Struct, frozen=True):
    answer: Answer
    # Every finding the answer cites, by its id.
    findings: dict[str, FindingCard]
    theme: str
    # The other questions of its theme.
    related: list[QuestionLink]


class Overview(msgspec.Struct, frozen=True):
    studies: int
    full_texts: int
    findings: int
    first_year: int
    last_year: int
    # How many findings speak of each zone, and of each region.
    zones: dict[str, int]
    regions: dict[str, int]
    questions: list[QuestionLink]


class OpenPoint(msgspec.Struct, frozen=True):
    """Something the studies of one question leave unsettled."""

    slug: str
    theme: str
    question: str
    text: str


class Evidence(msgspec.Struct, frozen=True):
    # How many findings there are on each topic, and on each topic in each region.
    topics: dict[str, int]
    regions: dict[str, dict[str, int]]
    missing: list[OpenPoint]
    disputed: list[OpenPoint]


class Collection:
    """Everything published. The most telling finding is first, and the newest of two equal."""

    def __init__(self, readings: Sequence[Reading], answers: Sequence[Answer]) -> None:
        self.readings = {each.study.id: with_plain_passages(each) for each in readings}
        records = [record for each in self.readings.values() for record in records_of(each)]
        self.findings = sorted(
            records, key=lambda each: (each.finding.interest, each.year), reverse=True
        )

        self._by_id = {each.id: each for each in self.findings}
        by_slug = {each.slug: each for each in answers}
        self.answers = [
            by_slug[slug] for theme in THEMES.values() for slug in theme if slug in by_slug
        ]
        self._links = {each.slug: self._question_link(each) for each in self.answers}

        self._links_citing: defaultdict[str, list[QuestionLink]] = defaultdict(list)
        for answer in self.answers:
            for finding_id in answer.cited():
                self._links_citing[finding_id].append(self._links[answer.slug])

    def overview(self) -> Overview:
        years = [each.study.year for each in self.readings.values()]
        findings = [each.finding for each in self.findings]

        return Overview(
            studies=len(self.readings),
            full_texts=sum(each.source == "full" for each in self.readings.values()),
            findings=len(findings),
            first_year=min(years),
            last_year=max(years),
            zones=Counter(zone for each in findings for zone in each.zones),
            regions=Counter(region for each in findings for region in each.regions),
            questions=list(self._links.values()),
        )

    def evidence(self) -> Evidence:
        topics: Counter[str] = Counter()
        regions: defaultdict[str, Counter[str]] = defaultdict(Counter)
        for record in self.findings:
            topics.update(record.finding.topics)
            for region in record.finding.regions:
                regions[region].update(record.finding.topics)

        return Evidence(
            topics=topics,
            regions={region: dict(counts) for region, counts in regions.items()},
            missing=[_open_point(each, point) for each in self.answers for point in each.missing],
            disputed=[_open_point(each, point) for each in self.answers for point in each.disputed],
        )

    def answer(self, answer: Answer) -> AnswerDetail:
        theme = THEME_OF[answer.slug]
        return AnswerDetail(
            answer=answer,
            findings={each: self.card(self._by_id[each]) for each in sorted(answer.cited())},
            theme=theme,
            related=[
                link
                for link in self._links.values()
                if link.theme == theme and link.slug != answer.slug
            ],
        )

    def study(self, reading: Reading, related: Sequence[FindingRecord]) -> StudyDetail:
        return StudyDetail(
            study=reading.study,
            source=reading.source,
            date=reading.date,
            method=reading.method,
            recommendations=reading.recommendations,
            limits=reading.limits,
            findings=[
                StudyFinding(each.id, each.finding, self._links_citing.get(each.id, []))
                for each in records_of(reading)
            ],
            related=[self.card(each) for each in related],
        )

    def card(self, record: FindingRecord) -> FindingCard:
        reading = self.readings[record.study_id]
        return FindingCard(
            id=record.id,
            finding=record.finding,
            study_id=record.study_id,
            title=reading.study.title,
            year=record.year,
            authors=_short_authors(reading.study),
            publication=record.publication,
            venue=reading.study.source,
            source=reading.source,
        )

    def related(self, vectors: Vectors) -> dict[str, list[FindingRecord]]:
        """For each study with findings, those of other studies closest to its first one."""
        rows = {each.id: row for row, each in enumerate(self.findings)}
        with_findings = {
            study_id: records
            for study_id, reading in self.readings.items()
            if (records := records_of(reading))
        }
        firsts = [rows[records[0].id] for records in with_findings.values()]

        related: dict[str, list[FindingRecord]] = {}
        near = similarities(vectors[firsts], vectors)
        for (study_id, records), nearness in zip(with_findings.items(), near, strict=True):
            # Enough to spare the ones of the study itself.
            closest = nearest(nearness, RELATED + len(records))
            others = [self.findings[row] for row in closest]
            related[study_id] = [each for each in others if each.study_id != study_id][:RELATED]
        return related

    def _question_link(self, answer: Answer) -> QuestionLink:
        studies = {self._by_id[each].study_id for each in answer.cited()}
        readings = [self.readings[each] for each in studies]
        years = [each.study.year for each in readings]

        return QuestionLink(
            slug=answer.slug,
            theme=THEME_OF[answer.slug],
            question=answer.question,
            short=answer.short.text,
            studies=len(readings),
            full_texts=sum(each.source == "full" for each in readings),
            first_year=min(years),
            last_year=max(years),
            disputed=len(answer.disputed),
        )


def _open_point(answer: Answer, point: Statement) -> OpenPoint:
    return OpenPoint(answer.slug, THEME_OF[answer.slug], answer.question, point.text)


def _short_authors(study: Study) -> str:
    """The first author as a citation names them."""
    names = [each.name for each in study.authors if each.name]
    if len(names) > 2:
        return f"{names[0]} y otros"
    return " y ".join(names)
