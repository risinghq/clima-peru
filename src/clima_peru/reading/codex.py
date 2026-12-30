"""Asks a model through the Codex CLI, with its shell and the web off."""

import json
import subprocess
import tempfile

from pathlib import Path

import msgspec


# The longest studies take a model some minutes.
TIMEOUT_SECONDS = 900
OUT_OF_QUOTA = "usage limit"

# What the CLI would offer or explain to a model that writes code. Each question would carry it all,
# and it is longer than most abstracts.
UNUSED_TOOLS = (
    "shell_tool",
    "unified_exec",
    "view_image",
    "image_generation",
    "apps",
    "plugins",
    "goals",
    "multi_agent",
)
UNUSED_EXPLANATIONS = (
    "include_permissions_instructions",
    "include_apps_instructions",
    "include_environment_context",
    "skills.include_instructions",
)


class ModelError(RuntimeError):
    """The model gave no usable answer."""


class QuotaError(ModelError):
    """The account can ask nothing more for now, so the rest of a run would fail too."""


class Reply(msgspec.Struct, frozen=True):
    """What the model wrote, word for word, and the tokens it took."""

    text: str
    tokens_read: int
    tokens_written: int


class _Item(msgspec.Struct):
    type: str
    text: str = ""


class _Usage(msgspec.Struct):
    input_tokens: int = 0
    output_tokens: int = 0


class _Event(msgspec.Struct):
    type: str
    item: _Item | None = None
    error: dict[str, object] | None = None
    usage: _Usage | None = None


def ask(model: str, effort: str, instructions: str, question: str, schema: bytes) -> Reply:
    """One question, one answer in the form of the schema. The account is `CODEX_HOME`."""
    with tempfile.TemporaryDirectory(prefix="clima-ask-") as name:
        folder = Path(name)
        form = folder / "schema.json"
        form.write_bytes(schema)
        # In place of what the CLI tells a model by itself, which is about writing code.
        told = folder / "instructions.txt"
        told.write_text(instructions)
        # From a file, since the CLI at times waits for a pipe to close.
        asked = folder / "question.txt"
        asked.write_text(question, errors="replace")

        with asked.open() as stdin:
            done = subprocess.run(
                [
                    "codex",
                    "exec",
                    *("--model", model),
                    *("--effort", effort),
                    *("--sandbox", "read-only"),
                    *(word for tool in UNUSED_TOOLS for word in ("--disable", tool)),
                    *("--web-search", "disabled"),
                    *("--config", 'approval_policy="never"'),
                    *(
                        word
                        for name in UNUSED_EXPLANATIONS
                        for word in ("--config", f"{name}=false")
                    ),
                    *("--config", f"model_instructions_file={json.dumps(str(told))}"),
                    *("--output-schema", str(form)),
                    "--ignore-user-config",
                    "--ignore-rules",
                    "--ephemeral",
                    "--skip-git-repo-check",
                    "--json",
                    "Answer from the text on standard input.",
                ],
                cwd=folder,
                stdin=stdin,
                capture_output=True,
                text=True,
                timeout=TIMEOUT_SECONDS,
                check=False,
            )

    return _reply_in(done)


def _reply_in(done: subprocess.CompletedProcess[str]) -> Reply:
    try:
        # Not `splitlines`, which also cuts at characters that JSON leaves inside a string.
        events = [
            msgspec.json.decode(line, type=_Event)
            for line in done.stdout.split("\n")
            if line.startswith("{")
        ]
    except msgspec.DecodeError as error:
        message = f"the CLI printed an event that cannot be read: {error}"
        raise ModelError(message) from error

    messages = [
        each.item.text for each in events if each.item and each.item.type == "agent_message"
    ]
    # A run that broke may leave a first message that is not the answer.
    if done.returncode or not messages:
        failures = " ".join(str(each.error) for each in events if each.error)
        problem = failures or done.stderr or done.stdout
        kind = QuotaError if OUT_OF_QUOTA in problem.lower() else ModelError
        raise kind(problem[:300])

    used = [each.usage for each in events if each.usage]
    return Reply(
        messages[-1],
        sum(each.input_tokens for each in used),
        sum(each.output_tokens for each in used),
    )
