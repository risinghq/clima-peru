"""Writes a file whole, so a run that stops never leaves half of one."""

from pathlib import Path


def write_whole(file: Path, body: bytes) -> None:
    fresh = file.with_name(f".{file.name}.new")
    fresh.write_bytes(body)
    fresh.replace(file)
