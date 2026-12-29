"""A study, and the paper it is read from."""

import msgspec


# The ones that ask at most for the author's name and for the same licence.
FREE_LICENCES = frozenset({"cc-by", "cc-by-sa", "cc0", "public-domain"})


class Author(msgspec.Struct, frozen=True):
    name: str
    institutions: list[str]


class Study(msgspec.Struct, frozen=True):
    """What the site says about a study. A reading keeps it, so a build needs no download."""

    id: str
    title: str
    year: int
    # As OpenAlex names it: an article, a thesis, a preprint.
    kind: str
    source: str | None
    authors: list[Author]
    citations: int
    doi: str | None
    url: str
    open_url: str | None


class Paper(Study, frozen=True):
    """A study with what only its reader needs."""

    abstract: str
    # Open addresses that may hold the full text.
    copies: list[str]
    # Every licence a catalogue gives for a copy, as OpenAlex writes them: cc-by, cc-by-nc-nd.
    licences: list[str]

    @property
    def is_free(self) -> bool:
        """Whether anyone may publish its text again. A copy under a closer licence rules it out."""
        return bool(self.licences) and FREE_LICENCES.issuperset(self.licences)


def study_of(paper: Paper) -> Study:
    return msgspec.convert(paper, Study, from_attributes=True)
