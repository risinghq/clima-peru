"""What a reading holds. Each study has one file."""

from typing import Annotated, Literal

import msgspec

from clima_peru.paper import Study


Kind = Literal["observado", "proyectado", "solucion"]
Zone = Literal["mar", "costa", "valles", "puna", "nieve", "selva-alta", "selva-baja"]
Source = Literal["full", "abstract"]
# 5 would open the news, 1 is for specialists.
Interest = Literal[1, 2, 3, 4, 5]
# What people do about climate change: live with it, or cause less of it.
Response = Literal["adaptacion", "mitigacion"]


class Figure(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    """The one number of a finding, set large on the site."""

    value: Annotated[str, msgspec.Meta(description="The number with its unit, such as '−38 %'")]
    meaning: Annotated[str, msgspec.Meta(description="What it measures, in under 12 words")]


class Finding(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    message: str
    explanation: str
    quote: str
    figure: Figure | None
    kind: Kind
    zones: list[Zone]
    regions: list[str]
    topics: list[str]
    place: str | None
    period: str | None


class CheckedFinding(Finding, frozen=True, forbid_unknown_fields=True):
    """A finding whose quote is proven and that the judge let through."""

    interest: Interest
    responses: list[Response] = []


class Passage(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    """Something the study says of itself, and the sentence that proves it."""

    text: str
    quote: str


class Change(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    """What a check did to something a model wrote: dropped it, corrected it or left it."""

    # The message or the passage, as it was before.
    wrote: str
    outcome: str


class Made(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    """What did one step of a reading."""

    model: str
    # Empty in a reading from before they were recorded.
    rules: str


class Reading(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    study: Study
    source: Source
    # The fingerprint of the text that holds every quote here, or None when none was recorded.
    text: str | None
    date: str
    # The one that matters most is first.
    findings: list[CheckedFinding]
    limits: str | None
    method: Passage | None = None
    recommendations: list[Passage] = []
    # By the name of the step. One that is missing has not run.
    made: dict[str, Made] = {}
    changes: list[Change] = []
