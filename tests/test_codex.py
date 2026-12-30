"""What the model caller makes of what the Codex CLI prints, with a stand-in for the CLI."""

import json
import os

from pathlib import Path

import pytest

from clima_peru.reading import codex


def cli_prints(folder: Path, monkeypatch: pytest.MonkeyPatch, printed: str) -> None:
    (folder / "printed").write_text(printed)
    cli = folder / "codex"
    cli.write_text(f'#!/bin/sh\ncat "{folder}/printed"\n')
    cli.chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")


def ask() -> codex.Reply:
    return codex.ask("a-model", "low", "Answer.", "What does it say?", b"{}")


def message(text: str) -> str:
    event = {"type": "item.completed", "item": {"type": "agent_message", "text": text}}
    return json.dumps(event, ensure_ascii=False)


# Texts taken from a PDF hold these, and Python counts them as ends of line.
@pytest.mark.parametrize("separator", ["\u2028", "\u2029", "\x85"])
def test_an_answer_keeps_the_separators_of_the_text_it_quotes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, separator: str
) -> None:
    answer = f"La lluvia{separator}bajó 20%."
    used = json.dumps({"type": "turn.completed", "usage": {"input_tokens": 7, "output_tokens": 3}})
    cli_prints(tmp_path, monkeypatch, f"{message(answer)}\n{used}\n")

    assert ask() == codex.Reply(answer, 7, 3)


def test_output_that_was_cut_is_a_failure_of_the_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cli_prints(tmp_path, monkeypatch, message("La lluvia bajó 20%.")[:-5])

    with pytest.raises(codex.ModelError, match="cannot be read"):
        ask()
