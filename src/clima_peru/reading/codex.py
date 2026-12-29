"""Asks a model through the Codex CLI, with its shell and the web off."""

import hashlib
import json
import subprocess
import tempfile

from pathlib import Path

import msgspec


# It reads the studies, and is asked apart to judge what it wrote.
MODEL = "gpt-6.1-terra"
TIMEOUT_SECONDS = 420


class ModelError(RuntimeError):
    """The model gave no usable answer."""


class Step[Answer](msgspec.Struct, frozen=True):
    """One thing a model is asked to do, the same way each time."""

    model: str
    effort: str
    instructions: str
    answer: type[Answer]

    def ask(self, question: str) -> Answer:
        return ask(self.model, self.effort, self.instructions, question, self.answer)

    @property
    def rules(self) -> str:
        """Changes when the model, its effort, its instructions or the form of its answer do."""
        schema = msgspec.json.schema(self.answer)
        told = json.dumps([self.model, self.effort, self.instructions, schema], sort_keys=True)
        return hashlib.sha256(told.encode()).hexdigest()[:12]


class _Item(msgspec.Struct):
    type: str
    text: str = ""


class _Event(msgspec.Struct):
    type: str
    item: _Item | None = None
    error: dict[str, object] | None = None


def ask[Answer](
    model: str, effort: str, instructions: str, question: str, answer: type[Answer]
) -> Answer:
    """One question, one answer of the given type. The account is `CODEX_HOME`."""
    with tempfile.TemporaryDirectory(prefix="clima-ask-") as name:
        folder = Path(name)
        schema = folder / "schema.json"
        schema.write_bytes(msgspec.json.encode(msgspec.json.schema(answer)))
        # From a file, since the CLI at times waits for a pipe to close.
        asked = folder / "question.txt"
        asked.write_text(question)

        with asked.open() as stdin:
            done = subprocess.run(
                [
                    "codex",
                    "exec",
                    *("--model", model),
                    *("--effort", effort),
                    *("--sandbox", "read-only"),
                    *("--disable", "shell_tool"),
                    *("--web-search", "disabled"),
                    *("--config", 'approval_policy="never"'),
                    *("--config", f"developer_instructions={json.dumps(instructions)}"),
                    *("--output-schema", str(schema)),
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

    return _answer_in(done, answer)


def _answer_in[Answer](done: subprocess.CompletedProcess[str], answer: type[Answer]) -> Answer:
    events = [
        msgspec.json.decode(line, type=_Event)
        for line in done.stdout.splitlines()
        if line.startswith("{")
    ]
    messages = [
        each.item.text for each in events if each.item and each.item.type == "agent_message"
    ]
    # A run that broke may leave a first message that is not the answer.
    if done.returncode or not messages:
        failures = [str(each.error) for each in events if each.error]
        raise ModelError((" ".join(failures) or done.stderr or done.stdout)[:300])

    try:
        return msgspec.json.decode(messages[-1], type=answer)
    except msgspec.DecodeError as error:
        raise ModelError(str(error)) from error
