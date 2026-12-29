"""Tells a whole list of records from one a service cut short."""

# Records come and go while the pages are read, so a few may be missing or appear twice.
MOST_MISSING = 0.01


class IncompleteError(RuntimeError):
    """A service gave fewer records than it announced."""


def demand_whole(source: str, found: int, announced: int) -> None:
    if found < announced * (1 - MOST_MISSING):
        message = f"{source} announced {announced:,} records and gave {found:,}"
        raise IncompleteError(message)
