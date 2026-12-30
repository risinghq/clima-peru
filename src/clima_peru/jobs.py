"""Runs one job on many items at once, and reports each as it ends."""

from collections.abc import Callable, Sequence
from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from subprocess import TimeoutExpired

import httpx2

from clima_peru.reading.codex import ModelError, QuotaError


# A model fails now and then. This many times in a row, it is the account or the network, and the
# rest of the run would fail too.
FAILED_IN_A_ROW = 10


def run_jobs[Item](
    items: Sequence[Item], job: Callable[[Item], str], workers: int, name: Callable[[Item], str]
) -> int:
    """How many items were not done. Each one is reported and left for the next run."""
    in_a_row = 0
    with ThreadPoolExecutor(workers) as pool:
        running = {pool.submit(job, item): name(item) for item in items}

        for done, future in enumerate(as_completed(running), start=1):
            stop = ""
            try:
                outcome = future.result()
                in_a_row = 0
            except QuotaError as error:
                outcome, stop = f"failed: {error}", "no quota left"
            except (ModelError, TimeoutExpired) as error:
                in_a_row += 1
                outcome = f"failed: {error}"
                if in_a_row == FAILED_IN_A_ROW:
                    stop = f"{in_a_row} failed in a row"
            except (OSError, httpx2.HTTPError) as error:
                outcome = f"failed: {error}"

            print(f"[{done}/{len(items)}] {running[future]} {outcome}", flush=True)
            if stop:
                print(f"stopping, {stop}", flush=True)
                # What already runs may still end well, and is kept.
                pool.shutdown(cancel_futures=True)
                break

    return sum(not _went_well(each) for each in running)


def _went_well(future: Future[str]) -> bool:
    return not future.cancelled() and future.exception() is None
