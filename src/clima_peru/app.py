"""The HTTP API, and the built site beside it."""

import os
import re

from collections import Counter
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Any, Literal

import msgspec

from litestar import Litestar, Request, Response, Router, get, route
from litestar.datastructures import CacheControlHeader, State
from litestar.di import NamedDependency, Provide
from litestar.exceptions import NotFoundException
from litestar.openapi import OpenAPIConfig
from litestar.params import FromPath, FromQuery, QueryParameter
from litestar.response import File
from litestar.static_files import (
    create_static_files_router,  # pyright: ignore[reportUnknownVariableType]
)
from litestar.types import ControllerRouterHandler

from clima_peru.answering.answer import Answer, Statement
from clima_peru.answering.themes import THEME_OF, THEMES
from clima_peru.embedder import Embedder
from clima_peru.export import as_bibtex, as_csv, as_ris
from clima_peru.finding_record import FindingRecord, records_of
from clima_peru.paper import Study
from clima_peru.reading.finding import CheckedFinding, Reading, Source
from clima_peru.search import Embeds, Facets, Filters, Library, Results, Sort
from clima_peru.store import Store


CitationFormat = Literal["bib", "ris"]
ExportFormat = Literal["csv", "bib", "ris"]

# Litestar adds the charset to a text type itself.
MEDIA_TYPES: dict[ExportFormat, str] = {
    "csv": "text/csv",
    "bib": "application/x-bibtex; charset=utf-8",
    "ris": "application/x-research-info-systems; charset=utf-8",
}

PAGE_SIZE = 18
# The findings the home page shows for each zone.
ZONE_FINDINGS = 4
# A longer figure does not fit the drawing of its zone.
FIGURE_LENGTH = 9
NUMBER = re.compile(r"\d+(?:,\d+)?")
# The site's own addresses. Any other path is a real 404.
SITE_PATHS = [
    "/",
    "/hallazgos",
    "/preguntas",
    "/preguntas/{slug:str}",
    "/estudios/{study_id:str}",
    "/vacios",
    "/metodo",
]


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


class FindingPage(msgspec.Struct, frozen=True):
    total: int
    page: int
    pages: int
    findings: list[FindingCard]
    facets: Facets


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
    limits: str | None
    findings: list[StudyFinding]
    related: list[FindingCard]


class AnswerDetail(msgspec.Struct, frozen=True):
    answer: Answer
    # Every finding the answer cites, by its id.
    findings: dict[str, FindingCard]


class ZoneSummary(msgspec.Struct, frozen=True):
    zone: str
    total: int
    findings: list[FindingCard]


class Overview(msgspec.Struct, frozen=True):
    studies: int
    full_texts: int
    findings: int
    first_year: int
    last_year: int
    zones: list[ZoneSummary]
    # How many findings speak of each region.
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


def library_of(state: State) -> Library:
    library: Library = state.library
    return library


def results_of(
    library: NamedDependency[Library],
    q: Annotated[str, QueryParameter(max_length=300)] = "",
    zone: FromQuery[list[str] | None] = None,
    topic: FromQuery[list[str] | None] = None,
    region: FromQuery[list[str] | None] = None,
    kind: FromQuery[list[str] | None] = None,
    publication: FromQuery[list[str] | None] = None,
    since: FromQuery[int | None] = None,
    until: FromQuery[int | None] = None,
    sort: FromQuery[Sort] = "relevance",
) -> Results:
    """What the address asks for. The list and its download read it the same way."""
    filters = Filters(
        zones=frozenset(zone or ()),
        topics=frozenset(topic or ()),
        regions=frozenset(region or ()),
        kinds=frozenset(kind or ()),
        publications=frozenset(publication or ()),
        since=since,
        until=until,
    )
    return library.search(q, filters, sort)


@get("/findings", sync_to_thread=True)
def list_findings(
    library: NamedDependency[Library],
    results: NamedDependency[Results],
    page: Annotated[int, QueryParameter(ge=1)] = 1,
) -> FindingPage:
    """Search the findings. Repeat a filter, such as `zone`, to widen the search."""
    start = (page - 1) * PAGE_SIZE

    return FindingPage(
        total=len(results.findings),
        page=page,
        pages=-(-len(results.findings) // PAGE_SIZE),
        findings=[_card(library, each) for each in results.findings[start : start + PAGE_SIZE]],
        facets=results.facets,
    )


@get("/findings/export", sync_to_thread=True)
def export_findings(
    library: NamedDependency[Library],
    results: NamedDependency[Results],
    file_format: Annotated[ExportFormat, QueryParameter(name="format")] = "csv",
) -> Response[str]:
    """Every finding of a search as CSV, or its studies as BibTeX or RIS."""
    readings = [library.readings[each.study_id] for each in results.findings]
    if file_format == "csv":
        text = as_csv(zip(results.findings, readings, strict=True))
        return _download(text, "clima-peru", file_format)

    # A study with several findings is one reference.
    studies = {each.study.id: each.study for each in readings}
    return _cite(list(studies.values()), "clima-peru", file_format)


@get("/evidence", sync_to_thread=False)
def read_evidence(library: NamedDependency[Library]) -> Evidence:
    """How much there is on each topic in each region, and what stays unsettled."""
    topics: Counter[str] = Counter()
    regions: dict[str, Counter[str]] = {}
    for record in library.findings.values():
        topics.update(record.finding.topics)
        for region in record.finding.regions:
            regions.setdefault(region, Counter()).update(record.finding.topics)

    answers = _answers_by_theme(library)
    return Evidence(
        topics=topics,
        regions={region: dict(counts) for region, counts in regions.items()},
        missing=[_open_point(each, point) for each in answers for point in each.missing],
        disputed=[_open_point(each, point) for each in answers for point in each.disputed],
    )


@get("/studies/{study_id:str}", sync_to_thread=False)
def read_study(library: NamedDependency[Library], study_id: FromPath[str]) -> StudyDetail:
    reading = _reading_named(library, study_id)
    records = records_of(reading)
    return StudyDetail(
        study=reading.study,
        source=reading.source,
        date=reading.date,
        limits=reading.limits,
        findings=[
            StudyFinding(
                id=each.id,
                finding=each.finding,
                questions=[
                    _question_link(library, library.answers[slug])
                    for slug in library.answers_citing(each.id)
                ],
            )
            for each in records
        ],
        related=[_card(library, each) for each in library.related(records[0])] if records else [],
    )


@get("/studies/{study_id:str}/cite", sync_to_thread=False)
def cite_study(
    library: NamedDependency[Library],
    study_id: FromPath[str],
    file_format: Annotated[CitationFormat, QueryParameter(name="format")] = "bib",
) -> Response[str]:
    """The reference of one study, for a reference manager."""
    return _cite([_reading_named(library, study_id).study], study_id, file_format)


@get("/questions/{slug:str}", sync_to_thread=False)
def read_question(library: NamedDependency[Library], slug: FromPath[str]) -> AnswerDetail:
    answer = library.answers.get(slug)
    if answer is None:
        raise NotFoundException(detail=f"No question has the name {slug}")

    cited = {each for statement in answer.statements() for each in statement.findings}
    return AnswerDetail(
        answer=answer,
        findings={each: _card(library, library.findings[each]) for each in sorted(cited)},
    )


@get("/overview", sync_to_thread=False)
def read_overview(library: NamedDependency[Library]) -> Overview:
    years = [each.study.year for each in library.readings.values()]
    findings = [each.finding for each in library.findings.values()]
    zones = Counter(zone for each in findings for zone in each.zones)
    regions = Counter(region for each in findings for region in each.regions)

    return Overview(
        studies=len(library.readings),
        full_texts=sum(each.source == "full" for each in library.readings.values()),
        findings=len(library.findings),
        first_year=min(years),
        last_year=max(years),
        zones=_zone_summaries(library, zones),
        regions=regions,
        questions=[_question_link(library, each) for each in _answers_by_theme(library)],
    )


@get("/health", sync_to_thread=False)
def read_health(library: NamedDependency[Library]) -> dict[str, int]:
    return {"findings": len(library.findings)}


def _reading_named(library: Library, study_id: str) -> Reading:
    reading = library.readings.get(study_id)
    if reading is None:
        raise NotFoundException(detail=f"No study has the id {study_id}")
    return reading


def _cite(studies: list[Study], name: str, file_format: CitationFormat) -> Response[str]:
    text = as_bibtex(studies) if file_format == "bib" else as_ris(studies)
    return _download(text, name, file_format)


def _download(text: str, name: str, file_format: ExportFormat) -> Response[str]:
    return Response(
        text,
        media_type=MEDIA_TYPES[file_format],
        headers={"Content-Disposition": f'attachment; filename="{name}.{file_format}"'},
    )


def _answers_by_theme(library: Library) -> list[Answer]:
    slugs = (slug for theme in THEMES.values() for slug in theme)
    return [library.answers[slug] for slug in slugs if slug in library.answers]


def _open_point(answer: Answer, point: Statement) -> OpenPoint:
    return OpenPoint(answer.slug, THEME_OF[answer.slug], answer.question, point.text)


def _card(library: Library, record: FindingRecord) -> FindingCard:
    reading = library.readings[record.study_id]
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


def _short_authors(study: Study) -> str:
    """The first author as a citation names them."""
    names = [each.name for each in study.authors if each.name]
    if len(names) > 2:
        return f"{names[0]} y otros"
    return " y ".join(names)


def _zone_summaries(library: Library, totals: Counter[str]) -> list[ZoneSummary]:
    """Choose what each zone shows. One study speaks once in the whole country, and so
    does one fact."""
    summaries: list[ZoneSummary] = []
    told: list[FindingRecord] = []

    # A zone with few findings chooses first, because it has less to choose from.
    for zone, total in sorted(totals.items(), key=lambda each: each[1]):
        chosen: list[FindingRecord] = []
        for each in library.search("", Filters(zones=frozenset([zone])), "interest").findings:
            if not _explains_its_figure(each.finding):
                continue
            if any(each.study_id == other.study_id for other in told):
                continue
            if library.repeats(each, told):
                continue

            told.append(each)
            chosen.append(each)
            if len(chosen) == ZONE_FINDINGS:
                break
        summaries.append(ZoneSummary(zone, total, [_card(library, each) for each in chosen]))
    return summaries


def _explains_its_figure(finding: CheckedFinding) -> bool:
    """Whether a short figure can stand over the message, because the message says it."""
    figure = finding.figure
    if figure is None or len(figure.value) > FIGURE_LENGTH:
        return False
    return all(number in finding.message for number in NUMBER.findall(figure.value))


def _question_link(library: Library, answer: Answer) -> QuestionLink:
    cited = {each for statement in answer.statements() for each in statement.findings}
    readings = [library.readings[each] for each in {library.findings[id].study_id for id in cited}]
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


def create_app(corpus: Path, site: Path | None = None, embedder: Embeds | None = None) -> Litestar:
    @asynccontextmanager
    async def open_library(app: Litestar) -> AsyncGenerator[None]:
        store = Store(corpus)
        try:
            app.state.library = Library(store, embedder or Embedder())
            yield
        finally:
            store.close()

    api = Router(
        "/api",
        route_handlers=[
            list_findings,
            export_findings,
            read_study,
            cite_study,
            read_question,
            read_overview,
            read_evidence,
            read_health,
        ],
        dependencies={
            "library": Provide(library_of, sync_to_thread=False),
            "results": Provide(results_of, sync_to_thread=True),
        },
    )
    return Litestar(
        route_handlers=[api, *(_site_handlers(site) if site else ())],
        exception_handlers={NotFoundException: _not_found_handler(site)} if site else {},
        lifespan=[open_library],
        openapi_config=OpenAPIConfig(title="Clima Perú", version="2", path="/api/docs"),
    )


def _not_found_handler(
    site: Path,
) -> Callable[[Request[Any, Any, Any], NotFoundException], Response[Any]]:
    page = (site / "index.html").read_bytes()

    def answer(request: Request[Any, Any, Any], error: NotFoundException) -> Response[Any]:
        if request.url.path.startswith(("/api/", "/assets/")):
            body = {"status_code": 404, "detail": error.detail}
            return Response(body, status_code=404)
        return Response(page, status_code=404, media_type="text/html")

    return answer


def _site_handlers(site: Path) -> list[ControllerRouterHandler]:
    # Link checkers and uptime monitors ask with HEAD.
    @route(SITE_PATHS, http_method=["GET", "HEAD"], include_in_schema=False, sync_to_thread=False)
    def read_site() -> File:
        return File(site / "index.html", media_type="text/html", content_disposition_type="inline")

    # Vite puts a hash of the content in these names.
    assets = create_static_files_router(
        "/assets",
        [site / "assets"],
        cache_control=CacheControlHeader(max_age=31_536_000, immutable=True),
        include_in_schema=False,
    )
    return [read_site, assets]


def from_environment() -> Litestar:
    """The factory uvicorn runs."""
    site = os.environ.get("CLIMA_SITE")
    corpus = Path(os.environ.get("CLIMA_CORPUS", "data/corpus.sqlite"))
    return create_app(corpus, Path(site) if site else None)
