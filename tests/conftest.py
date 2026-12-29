from collections.abc import Iterator, Sequence

import msgspec
import numpy as np
import pytest

from litestar import Litestar
from litestar.testing import TestClient

from clima_peru.answering.answer import Answer, Statement
from clima_peru.app import create_app
from clima_peru.embedder import Vectors
from clima_peru.finding_record import records_of
from clima_peru.paper import Author, Paper, Study
from clima_peru.reading.finding import CheckedFinding, Figure, Passage, Reading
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


GLACIER = Reading(
    study=Study(
        id="W1",
        title="Retroceso glaciar en la Cordillera Blanca",
        year=2019,
        kind="article",
        source="Revista de Glaciares",
        authors=[Author(name="Ana Quispe", institutions=["INAIGEM"])],
        citations=40,
        doi="10.1/glaciar",
        url="https://doi.org/10.1/glaciar",
        open_url="https://example.org/glaciar.pdf",
    ),
    source="full",
    reader="reader",
    judge="judge",
    date="2026-12-20",
    findings=[
        CheckedFinding(
            message="El glaciar perdió casi la mitad de su tamaño en veinte años.",
            explanation="Midieron el área del hielo con imágenes de satélite entre 2000 y 2020.",
            quote="El área glaciar se redujo 48% entre 2000 y 2020.",
            figure=Figure(value="48 %", meaning="reducción del área glaciar"),
            kind="observado",
            zones=["nieve"],
            regions=["ancash"],
            topics=["glaciares", "agua"],
            place="Cordillera Blanca",
            period="2000–2020",
            interest=5,
        )
    ],
    limits="No midieron el espesor del hielo.",
    method=Passage(
        text="Compararon imágenes de satélite de 2000 y 2020.",
        quote="Se compararon imágenes satelitales de los años 2000 y 2020.",
    ),
    recommendations=[
        Passage(
            text="Medir el espesor del hielo.",
            quote="Se recomienda medir el espesor del hielo en estudios futuros.",
        )
    ],
    describer="describer",
)


def glacier_paper(abstract: str = "") -> Paper:
    fields = msgspec.to_builtins(GLACIER.study) | {"abstract": abstract, "copies": []}
    return msgspec.convert(fields, Paper)


def reading(study_id: str, title: str, year: int, author: str, finding: CheckedFinding) -> Reading:
    study = msgspec.structs.replace(
        GLACIER.study, id=study_id, title=title, year=year, authors=[Author(author, ["UPCH"])]
    )
    return msgspec.structs.replace(GLACIER, study=study, findings=[finding], source="abstract")


DENGUE = reading(
    "W2",
    "Climate and dengue in Piura",
    2023,
    "Luis Rojas",
    msgspec.structs.replace(
        GLACIER.findings[0],
        message="Los años más cálidos trajeron más casos de dengue en Piura.",
        explanation="Compararon la temperatura y los casos registrados cada año.",
        quote="Warmer years brought more dengue cases to the coast.",
        figure=None,
        zones=["costa"],
        regions=["piura"],
        topics=["salud"],
        place="Piura",
        interest=3,
    ),
)
POTATO = reading(
    "W3",
    "Potato yields in a warmer Puno",
    2021,
    "Ana Quispe",
    msgspec.structs.replace(
        GLACIER.findings[0],
        message="La papa rendiría 20 % menos en el Altiplano si faltan las lluvias.",
        explanation="Calcularon la cosecha con el agua que habría en el futuro.",
        quote="Potato yields would fall by 20% under the dry scenario.",
        figure=Figure(value="20 %", meaning="caída de la cosecha"),
        kind="proyectado",
        zones=["puna", "valles"],
        regions=["puno"],
        topics=["agricultura", "agua"],
        place="Altiplano",
        interest=4,
        responses=["adaptacion"],
    ),
)
READINGS = [GLACIER, DENGUE, POTATO]

GLACIER_ID, DENGUE_ID, POTATO_ID = (records_of(each)[0].id for each in READINGS)

WATER = Answer(
    slug="agua-de-los-glaciares",
    question="¿Qué pasará con el agua?",
    short=Statement("Habrá menos hielo y la papa rendiría menos.", [GLACIER_ID, POTATO_ID]),
    known=[Statement("El glaciar perdió 48 % de su área.", [GLACIER_ID])],
    disputed=[],
    missing=[Statement("Nadie midió el espesor del hielo.", [GLACIER_ID])],
    actions=[],
    writer="writer",
    date="2026-12-21",
)


# The API only reads, so every test can ask the same one.
@pytest.fixture(scope="session")
def client(tmp_path_factory: pytest.TempPathFactory) -> Iterator[TestClient[Litestar]]:
    folder = tmp_path_factory.mktemp("clima")
    embedder = SubjectEmbedder()
    findings = [finding for each in READINGS for finding in each.findings]
    vectors = embedder.embed([f"{each.message} {each.explanation}" for each in findings])

    corpus = folder / "corpus.sqlite"
    write_store(corpus, READINGS, [WATER], [vector.tobytes() for vector in vectors])

    site = folder / "site"
    (site / "assets").mkdir(parents=True)
    (site / "index.html").write_text("<title>Clima Perú</title>")
    (site / "assets" / "app.js").write_text("export {}")

    with TestClient(create_app(corpus, site, embedder)) as opened:
        yield opened
