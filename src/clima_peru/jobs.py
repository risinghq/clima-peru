"""Runs one job on many items at once, and reports each as it ends."""

from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from subprocess import TimeoutExpired

import httpx2

from clima_peru.reading.codex import ModelError


def run_jobs[Item](
    items: Sequence[Item], job: Callable[[Item], str], workers: int, name: Callable[[Item], str]
) -> int:
    """How many items failed. Each one is reported and left for the next run."""
    failed = 0
    with ThreadPoolExecutor(workers) as pool:
        running = {pool.submit(job, item): name(item) for item in items}

        for done, future in enumerate(as_completed(running), start=1):
            try:
                outcome = future.result()
            except (ModelError, OSError, TimeoutExpired, httpx2.HTTPError) as error:
                failed += 1
                outcome = f"failed: {error}"
            print(f"[{done}/{len(items)}] {running[future]} {outcome}", flush=True)

    return failed
