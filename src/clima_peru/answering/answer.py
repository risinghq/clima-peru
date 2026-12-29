"""What an answer holds. Each question has one file in `answers/`, open to correction."""

import msgspec


class Statement(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    """One thing the answer says, and the ids of the findings that say it."""

    text: str
    findings: list[str]


class Answer(msgspec.Struct, frozen=True, forbid_unknown_fields=True, omit_defaults=True):
    slug: str
    question: str
    short: Statement
    known: list[Statement]
    # Where studies disagree, what nobody measured, and what was tried and worked.
    disputed: list[Statement]
    missing: list[Statement]
    actions: list[Statement]
    writer: str
    date: str
    # The model that held each statement against its findings, and the rules both ran with. An
    # answer from before they were recorded lacks them.
    checker: str | None = None
    rules: dict[str, str] = {}

    def statements(self) -> list[Statement]:
        return [self.short, *self.known, *self.disputed, *self.missing, *self.actions]

    def cited(self) -> set[str]:
        """The ids of every finding the answer rests on."""
        return {each for statement in self.statements() for each in statement.findings}
