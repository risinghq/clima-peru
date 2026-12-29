import json
import subprocess

from collections.abc import Iterator, Sequence
from pathlib import Path

import httpx2 as httpx
import msgspec
import numpy as np
import pytest

from clima_peru.answering.answer import Answer, Statement
from clima_peru.finding_record import records_of
from clima_peru.paper import Author, Paper, Study
from clima_peru.published import Collection
from clima_peru.reading.finding import CheckedFinding, Figure, Made, Passage, Reading
from clima_peru.site_data import write_site_data
from clima_peru.vectors import MODEL, Vectors, text_of


WEB = Path(__file__).parent.parent / "web"

SHELL = """<!doctype html>
<html><head>
<title>Qué sabe la ciencia | rising.sh</title>
<meta name="description" content="Todo">
<meta property="og:title" content="Qué sabe la ciencia">
<meta property="og:description" content="Todo">
<link rel="stylesheet" crossorigin href="/assets/index.css">
</head><body><div id="app"></div></body></html>"""

MANIFEST = {
    "index.html": {"file": "assets/index.js", "css": ["assets/index.css"]},
    "src/pages/study.tsx": {
        "file": "assets/study.js",
        "css": ["assets/study.css"],
        "imports": ["index.html", "_quote.js"],
    },
    "_quote.js": {"file": "assets/quote.js"},
}

STYLES = {
    "assets/index.css": "body { color: black }",
    "assets/study.css": "h1::after { content: '$&' }",
}

# A few axes for each subject, so a test decides what is near what. web/worker/sample-server.ts
# gives a question the same ones.
SUBJECTS = ("glaci", "dengue", "papa")
# One component alone would not fit in the byte that holds it.
AXES_PER_SUBJECT = 16


def subject_vectors(texts: Sequence[str]) -> Vectors:
    """Point each text at the one subject it names."""
    named = [[subject in text.lower() for subject in SUBJECTS] for text in texts]
    axes = np.repeat(np.array(named, dtype=np.int8), AXES_PER_SUBJECT, axis=1)
    return axes * np.int8(MODEL.scale / AXES_PER_SUBJECT**0.5)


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
    text="0123456789abcdef",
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
    made={"read": Made(model="reader", rules="older"), "judge": Made(model="judge", rules="older")},
)


def glacier_paper(abstract: str = "") -> Paper:
    own = {"abstract": abstract, "copies": [], "licences": ["cc-by"]}
    return msgspec.convert(msgspec.to_builtins(GLACIER.study) | own, Paper)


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


@pytest.fixture(scope="session")
def sample_server(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Build the Worker of web/worker/sample-server.ts, since Bun alone cannot compile the pages."""
    folder = tmp_path_factory.mktemp("worker")
    command = ["node_modules/.bin/vite", "build", "--ssr", "worker/sample-server.ts"]
    options = ["--outDir", str(folder), "--logLevel", "warn"]
    subprocess.run([*command, *options], cwd=WEB, check=True)
    return folder / "sample-server.js"


# The API only reads, so every test can ask the same one.
@pytest.fixture(scope="session")
def client(sample_server: Path, tmp_path_factory: pytest.TempPathFactory) -> Iterator[httpx.Client]:
    """Ask the Worker over HTTP, with the files a build would give it."""
    site = tmp_path_factory.mktemp("site")
    (site / "index.html").write_text(SHELL)
    (site / "manifest.json").write_text(json.dumps(MANIFEST))
    (site / "assets").mkdir()
    for path, styles in STYLES.items():
        (site / path).write_text(styles)

    collection = Collection(READINGS, [WATER])
    vectors = subject_vectors([text_of(each) for each in collection.findings])
    write_site_data(site / "data", collection, vectors)

    command = ["bun", str(sample_server), str(site)]
    with subprocess.Popen(command, stdout=subprocess.PIPE, text=True) as server:
        assert server.stdout is not None
        address = server.stdout.readline().strip()
        try:
            with httpx.Client(base_url=address) as opened:
                yield opened
        finally:
            server.terminate()
