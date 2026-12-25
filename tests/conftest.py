from collections.abc import Iterator, Sequence
from pathlib import Path

import msgspec
import numpy as np
import pytest

from litestar import Litestar
from litestar.testing import TestClient

from clima_peru.app import create_app
from clima_peru.embedder import Vectors
from clima_peru.paper import Author, Paper
from clima_peru.store import write_store


# One axis for each subject, so a test decides what is near what.
SUBJECTS = ("glaci", "dengue", "papa", "potato")
SAME_MEANING = {"potato": "papa"}


class SubjectEmbedder:
    """Points a text at the subjects it names."""

    def embed(self, texts: Sequence[str]) -> Vectors:
        vectors = np.full((len(texts), len(SUBJECTS) + 1), 0.0, dtype=np.float32)
        for row, text in enumerate(texts):
            for subject in SUBJECTS:
                if subject in text.lower():
                    vectors[row, SUBJECTS.index(SAME_MEANING.get(subject, subject))] = 1
            if not vectors[row].any():
                vectors[row, -1] = 1

        return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


GLACIER = Paper(
    id="W1",
    title="Retroceso glaciar en la Cordillera Blanca",
    abstract="Medimos el área de los glaciares.",
    year=2019,
    language="es",
    kind="article",
    source="Revista de Glaciares",
    authors=[Author(name="Ana Quispe", institutions=["INAIGEM"])],
    citations=40,
    doi="10.1/glaciar",
    url="https://doi.org/10.1/glaciar",
    open_url="https://example.org/glaciar.pdf",
    topics=["glaciares", "agua"],
    approaches=[],
    regions=["ancash"],
)
DENGUE = msgspec.structs.replace(
    GLACIER,
    id="W2",
    title="Climate and dengue in Piura",
    abstract="Warm years bring dengue.",
    year=2023,
    authors=[Author(name="Luis Rojas", institutions=["UPCH"])],
    citations=5,
    open_url=None,
    topics=["salud"],
    approaches=["adaptacion"],
    regions=["piura"],
)
POTATO = msgspec.structs.replace(
    GLACIER,
    id="W3",
    title="Potato yields in a warmer Puno",
    abstract="Potato loses land to frost.",
    year=2021,
    authors=[Author(name="Ana Quispe", institutions=["CIP"])],
    citations=90,
    topics=["agricultura", "agua"],
    approaches=["adaptacion"],
    regions=["puno"],
)


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient[Litestar]]:
    corpus = tmp_path / "corpus.sqlite"
    papers = [GLACIER, DENGUE, POTATO]
    embedder = SubjectEmbedder()
    vectors = embedder.embed([f"{paper.title} {paper.abstract}" for paper in papers])
    write_store(corpus, papers, [vector.tobytes() for vector in vectors])

    site = tmp_path / "site"
    (site / "assets").mkdir(parents=True)
    (site / "index.html").write_text("<title>Clima Perú</title>")
    (site / "assets" / "app.js").write_text("export {}")

    with TestClient(create_app(corpus, site, embedder)) as opened:
        yield opened
