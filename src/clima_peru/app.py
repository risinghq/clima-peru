"""The HTTP API, and the built site beside it."""

import os
import re

from collections import Counter
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Any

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

from clima_peru.answering.answer import Answer
from clima_peru.embedder import Embedder
from clima_peru.finding_record import FindingRecord, records_of
from clima_peru.paper import Study
from clima_peru.reading.finding import CheckedFinding, Source
from clima_peru.search import Embeds, Facets, Filters, Library, Sort
from clima_peru.store import Store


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
    source: Source


class FindingPage(msgspec.Struct, frozen=True):
    total: int
    page: int
    pages: int
    findings: list[FindingCard]
    facets: Facets


class QuestionLink(msgspec.Struct, frozen=True):
    slug: str
    question: str
    short: str
    # The studies behind the answer.
    studies: int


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


def library_of(state: State) -> Library:
    library: Library = state.library
    return library


@get("/findings", sync_to_thread=True)
def list_findings(
    library: NamedDependency[Library],
    q: Annotated[str, QueryParameter(max_length=300)] = "",
    zone: FromQuery[list[str] | None] = None,
    topic: FromQuery[list[str] | None] = None,
    region: FromQuery[list[str] | None] = None,
    kind: FromQuery[list[str] | None] = None,
    sort: FromQuery[Sort] = "relevance",
    page: Annotated[int, QueryParameter(ge=1)] = 1,
) -> FindingPage:
    """Search the findings. Repeat `zone`, `topic`, `region` or `kind` to widen it."""
    filters = Filters(
        zones=frozenset(zone or ()),
        topics=frozenset(topic or ()),
        regions=frozenset(region or ()),
        kinds=frozenset(kind or ()),
    )
    results = library.search(q, filters, sort)
    start = (page - 1) * PAGE_SIZE

    return FindingPage(
        total=len(results.findings),
        page=page,
        pages=-(-len(results.findings) // PAGE_SIZE),
        findings=[_card(library, each) for each in results.findings[start : start + PAGE_SIZE]],
        facets=results.facets,
    )


@get("/studies/{study_id:str}", sync_to_thread=False)
def read_study(library: NamedDependency[Library], study_id: FromPath[str]) -> StudyDetail:
    reading = library.readings.get(study_id)
    if reading is None:
        raise NotFoundException(detail=f"No study has the id {study_id}")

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
        questions=[_question_link(library, each) for each in library.answers.values()],
    )


@get("/health", sync_to_thread=False)
def read_health(library: NamedDependency[Library]) -> dict[str, int]:
    return {"findings": len(library.findings)}


def _card(library: Library, record: FindingRecord) -> FindingCard:
    reading = library.readings[record.study_id]
    return FindingCard(
        id=record.id,
        finding=record.finding,
        study_id=record.study_id,
        title=reading.study.title,
        year=reading.study.year,
        authors=_short_authors(reading.study),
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
    studies = {library.findings[each].study_id for each in cited}
    return QuestionLink(answer.slug, answer.question, answer.short.text, len(studies))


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
        route_handlers=[list_findings, read_study, read_question, read_overview, read_health],
        dependencies={"library": Provide(library_of, sync_to_thread=False)},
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
