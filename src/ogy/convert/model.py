"""Plain records of one dry run: nothing here reads v1 code or writes a knowledge base."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol
lazy from collections.abc import Callable

lazy from ogy.v3.values import Value

CONVERTED = "converted"
MERGED = "merged"
FOLDED = "folded"
REFUSED = "refused"
LOST = "lost"
REMOVED = "removed"
AWAITING = "awaiting-4b"
PARTIAL = "partial"


@dataclass(frozen=True)
class IdentityRow:
    """One v1 address and where it lands. `part` names the owner field for a nested record."""

    v1: str
    v3: str | None
    status: str
    note: str = ""
    part: str | None = None


@dataclass(frozen=True)
class FieldRow:
    """One top-level v1 field and its single home: converted, lost or awaiting phase 4b."""

    v1: str
    name: str
    status: str


@dataclass(frozen=True)
class Loss:
    """Something with no v3 home, with the design-v3 §9 row that cuts it. `name` is empty for a whole entry."""

    v1: str
    name: str
    row: str
    detail: str = ""


@dataclass(frozen=True)
class Note:
    """A reading the owner reviews in phase 4b: converted, but its meaning moved."""

    v1: str
    text: str
    detail: str = ""


@dataclass(frozen=True)
class Refusal:
    identity: str
    members: tuple[str, ...]
    reason: str


@dataclass(frozen=True)
class Gate:
    """What only v1 can say, handed in by the command (the converter itself imports no v1 module): whether a removed snapshot's fields
    pass v1's field check, and whether an original address, kind and parent belong to v1's ontology."""

    snapshot_ok: Callable[[str, Value], bool]
    origin_ok: Callable[[str, str, Value], bool]


class V1History(Protocol):
    """What only Git can say about a v1 knowledge base: when each answer was written and what the entries were then. Paths are
    relative to the knowledge base folder; a revision may be `<rev>^` for the state before a commit."""

    def answer_commits(self, path: str) -> list[tuple[str, int]]:
        """The commits, oldest first, in which the file's `answers` list grew, with how many answers each added."""
        ...

    def read(self, rev: str, path: str) -> str | None:
        """The file as it was at `rev`, or None when it did not exist there. A revision that cannot be read raises LookupError: an
        unreadable revision is no proof that the file was absent."""
        ...

    def moved(self, path: str) -> bool:
        """True when the file came to this path by a move (`ogy move`), so its history before the move is not this path's."""
        ...


@dataclass(frozen=True)
class AnswerRow:
    """One v1 owner answer: emitted as a v3 answer event, or listed with the reason history cannot establish it."""

    v1: str
    position: int
    emitted: bool
    reason: str = ""


def _always(*_: object) -> bool:
    return True


OPEN = Gate(_always, _always)


@dataclass
class Conversion:
    entries: dict[str, dict[str, Value]] = field(default_factory=dict)
    events: dict[str, dict[str, Value]] = field(default_factory=dict)
    content: dict[str, dict[str, Value]] = field(default_factory=dict)
    identity_map: list[IdentityRow] = field(default_factory=list)
    fields: list[FieldRow] = field(default_factory=list)
    losses: list[Loss] = field(default_factory=list)
    notes: list[Note] = field(default_factory=list)
    refusals: list[Refusal] = field(default_factory=list)
    invalid: list[tuple[str, str]] = field(default_factory=list)
    merged_pairs: int = 0
    answers: list[AnswerRow] = field(default_factory=list)

    def unaccounted(self) -> int:
        """Raw values the sweep found that no mapper read and no loss lists; zero in a complete run."""
        return sum(1 for loss in self.losses if loss.row.startswith("unaccounted"))

    built_files: int = 0
    built_lines: int = 0
    unread: list[tuple[str, str]] = field(default_factory=list)

    def counts(self) -> dict[str, int]:
        tally: dict[str, int] = {}
        for row in self.identity_map:
            tally[row.status] = tally.get(row.status, 0) + 1
        return tally

    def field_counts(self) -> dict[str, int]:
        tally: dict[str, int] = {}
        for row in self.fields:
            tally[row.status] = tally.get(row.status, 0) + 1
        return tally
