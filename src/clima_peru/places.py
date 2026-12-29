"""Where each thing is kept, from the root of a checkout."""

from pathlib import Path


# Git ignores this folder. `clima pull` fills it with what a release holds.
DATA = Path("data")

# What the project publishes, and all that `clima build` needs.
READINGS = DATA / "readings"
ANSWERS = DATA / "answers"
VECTORS = DATA / "vectors.txt"
# A sample judged apart and a second reading of another.
EVALUATION = DATA / "evaluation"

# What the catalogues list. A person saves SENAMHI's from a browser.
CANDIDATES = DATA / "candidates.json.gz"
REPOSITORIES = DATA / "repositories.json.gz"
SENAMHI = DATA / "senamhi.json"
# The studies of a release, for whoever has no catalogue here.
PAPERS = DATA / "papers.jsonl.gz"

TEXTS = DATA / "texts"
# What the models answered. A second reading has its own, or it would only repeat the first.
ASKED = DATA / "asked"
ASKED_AGAIN = DATA / "asked-again"

RELEASE = DATA / "release"
# What of a release is already here.
PULLED = DATA / "pulled.json"

# Git keeps these two: the release this code goes with, and what a person corrected.
PIN = Path("release.json")
CORRECTIONS = Path("corrections.json")

# Beside the built site, so a deploy uploads both as one version.
SITE_DATA = Path("web/dist/data")
