"""The HTTP API, and the built site beside it."""

import os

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

from clima_peru.embedder import Embedder
from clima_peru.paper import Paper
from clima_peru.search import Embeds, Facets, Filters, Library, Sort
from clima_peru.store import Store


PAGE_SIZE = 12
# The site's own addresses. Any other path is a real 404.
SITE_PATHS = ["/", "/estudios", "/estudios/{paper_id:str}", "/metodo"]


class PaperPage(msgspec.Struct, frozen=True):
    total: int
    page: int
    pages: int
    papers: list[Paper]
    facets: Facets


class PaperDetail(msgspec.Struct, frozen=True):
    paper: Paper
    related: list[Paper]


class Overview(msgspec.Struct, frozen=True):
    papers: int
    open_papers: int
    institutions: int
    first_year: int
    last_year: int
    years: dict[int, int]
    facets: Facets


def library_of(state: State) -> Library:
    library: Library = state.library
    return library


@get("/papers", sync_to_thread=True)
def list_papers(
    library: NamedDependency[Library],
    q: Annotated[str, QueryParameter(max_length=300)] = "",
    topic: FromQuery[list[str] | None] = None,
    region: FromQuery[list[str] | None] = None,
    approach: FromQuery[list[str] | None] = None,
    year_from: FromQuery[int | None] = None,
    year_to: FromQuery[int | None] = None,
    open_only: FromQuery[bool] = False,
    sort: FromQuery[Sort] = "relevance",
    page: Annotated[int, QueryParameter(ge=1)] = 1,
) -> PaperPage:
    """Search the corpus. Repeat `topic`, `region` or `approach` to widen it."""
    filters = Filters(
        topics=frozenset(topic or ()),
        regions=frozenset(region or ()),
        approaches=frozenset(approach or ()),
        year_from=year_from,
        year_to=year_to,
        open_only=open_only,
    )
    results = library.search(q, filters, sort)
    start = (page - 1) * PAGE_SIZE

    return PaperPage(
        total=len(results.papers),
        page=page,
        pages=-(-len(results.papers) // PAGE_SIZE),
        papers=results.papers[start : start + PAGE_SIZE],
        facets=results.facets,
    )


@get("/papers/{paper_id:str}", sync_to_thread=False)
def read_paper(library: NamedDependency[Library], paper_id: FromPath[str]) -> PaperDetail:
    paper = library.papers.get(paper_id)
    if paper is None:
        raise NotFoundException(detail=f"No paper has the id {paper_id}")

    return PaperDetail(paper=paper, related=library.related(paper))


@get("/overview", sync_to_thread=False)
def read_overview(library: NamedDependency[Library]) -> Overview:
    papers = library.papers.values()
    years = Counter(paper.year for paper in papers)
    institutions = {
        name for paper in papers for author in paper.authors for name in author.institutions
    }

    return Overview(
        papers=len(papers),
        open_papers=sum(paper.open_url is not None for paper in papers),
        institutions=len(institutions),
        first_year=min(years),
        last_year=max(years),
        years=dict(sorted(years.items())),
        facets=library.search("", Filters(), "newest").facets,
    )


@get("/health", sync_to_thread=False)
def read_health(library: NamedDependency[Library]) -> dict[str, int]:
    return {"papers": len(library.papers)}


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
        route_handlers=[list_papers, read_paper, read_overview, read_health],
        dependencies={"library": Provide(library_of, sync_to_thread=False)},
    )
    return Litestar(
        route_handlers=[api, *(_site_handlers(site) if site else ())],
        exception_handlers={NotFoundException: _not_found_handler(site)} if site else {},
        lifespan=[open_library],
        openapi_config=OpenAPIConfig(title="Clima Perú", version="1", path="/api/docs"),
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
