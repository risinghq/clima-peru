FROM oven/bun:1.4.5-slim AS web
WORKDIR /web
COPY web/package.json web/bun.lock ./
RUN bun install --frozen-lockfile
COPY web ./
RUN bun run build

FROM ghcr.io/astral-sh/uv:0.13.15-python3.13-trixie-slim AS api
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 FASTEMBED_CACHE_PATH=/models PATH="/app/.venv/bin:$PATH"
COPY api/pyproject.toml api/uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY api/src src
RUN uv sync --locked --no-dev

# A new value of CORPUS_MONTH downloads the studies again. The cache keeps the
# vectors of earlier builds, so only new studies are embedded. Loading the model
# at the end stores it in /models even when the cache held every vector.
FROM api AS corpus
ARG CORPUS_MONTH=none
RUN --mount=type=cache,target=/app/data \
    echo "corpus of $CORPUS_MONTH" \
    && clima fetch \
    && clima build \
    && cp data/corpus.sqlite /corpus.sqlite \
    && python -c "from clima_peru.embedder import Embedder; Embedder()"

FROM api
RUN useradd --system clima
COPY --from=corpus --chown=clima /models /models
COPY --from=corpus --chown=clima /corpus.sqlite /srv/corpus.sqlite
COPY --from=web /web/dist /srv/site
ENV CLIMA_CORPUS=/srv/corpus.sqlite CLIMA_SITE=/srv/site HF_HUB_OFFLINE=1
USER clima
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --start-interval=2s \
    CMD ["python", "-c", "import urllib.request as r; r.urlopen('http://127.0.0.1:8000/api/health')"]
CMD ["uvicorn", "--factory", "clima_peru.app:from_environment", "--host", "0.0.0.0", "--port", "8000"]
