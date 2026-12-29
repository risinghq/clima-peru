"""Reads scanned pages with Tesseract, for reports whose PDF holds no text or a garbled one."""

import os
import re
import shutil
import subprocess

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any


POINTS_PER_INCH = 72
RESOLUTION = 250
# A map sheet at full resolution takes gigabytes of memory.
LONGEST_SIDE = 6_000
PAGE_SECONDS = 300

WORD = re.compile(r"[^\W\d_]+")
# The commonest words of Spanish and English. They are over a quarter of clean prose.
COMMON = frozenset(
    WORD.findall(
        "de la el en los las del y que por con se una un para al es su como"
        " the of and in to a is for with on that are was"
    )
)
GARBLED = 0.24


def common_share(text: str) -> float:
    """How much of a text is common words: little in a bad scan, and in tables."""
    words = WORD.findall(text.lower())
    return sum(word in COMMON for word in words) / max(len(words), 1)


def is_garbled(text: str) -> bool:
    return common_share(text) < GARBLED


def can_read_scans() -> bool:
    return shutil.which("tesseract") is not None


def read_scan(document: Any) -> str:
    """The text on every page image of a PDFium document, whose lock the caller holds."""
    workers = max((os.cpu_count() or 2) - 1, 1)
    with ThreadPoolExecutor(workers) as pool:
        # The buffer keeps a long report from holding all its page images at once.
        return "\n".join(pool.map(_read_image, _images(document), buffersize=workers))


def _images(document: Any) -> Iterator[bytes]:
    for page in document:
        scale = min(RESOLUTION / POINTS_PER_INCH, LONGEST_SIDE / max(page.get_size()))
        pixels = page.render(scale=scale, grayscale=True).to_numpy()
        height, width = pixels.shape[:2]
        yield f"P5 {width} {height} 255\n".encode() + pixels.tobytes()


def _read_image(image: bytes) -> str:
    try:
        done = subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", "spa"],
            input=image,
            capture_output=True,
            timeout=PAGE_SECONDS,
            # Tesseract's own threads slow it down when several pages run at once.
            env=os.environ | {"OMP_THREAD_LIMIT": "1"},
            check=True,
        )
    except subprocess.TimeoutExpired:
        # The same mark that `excerpts.py` leaves where a text is cut.
        return "\n[…]\n"

    return done.stdout.decode(errors="replace")
