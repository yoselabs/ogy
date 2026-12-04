"""Who reads an entry, and what a change to it reaches: the one owner of reach (change-detection-design 3.3; decisions
software/ontology/decision/readers-are-rechecked, answered recheck-nearest-readers, and satisfier-reaches-its-rule, answered
holder-changed-rule-rechecked).

The kind files' `input` lines are the only declaration of what reads what. `reads` turns one declared path into what an entry reads
(the key of its built line, and what is read); the build hash (`Snapshot.parts`), the readers of an entry (`readers`) and the marked
set of a change (`reach`) are all made from it, so no second walk can disagree. A change marks the entry itself (one hand item) and its
nearest readers (a recheck each); it goes on only through a reader that is carried (no code unit of its own: it is built by what reads
it), so a reader that has a test or a place of its own is where it stops. `ogy impact`, the brief, `--via` and what a recheck waits for
are answered here.

Built here: decision software/ontology/decision/readers-are-rechecked.
Built here: decision software/ontology/decision/satisfier-reaches-its-rule.
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

from ogy.hops import VALUE
from ogy.kindinput import Track
from ogy.paths import ADDRESS, CONTENT, DERIVED, ID, LinkIndex

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.kinds import Kind
    from ogy.model import Address
    from ogy.paths import Hops

__all__ = [
    "How",
    "Read",
    "Reader",
    "index",
    "passes",
    "reads",
]


class How(StrEnum):
    """How an entry reads another."""

    CONTENT = "content"  # what the target is: its own fields, and through a carried target what that reads
    FIELDS = "fields"  # picked fields of the target, as they are
    ADDRESS = "address"  # the target's address, or the address of one of its parts: a change reaches it only when the set of them moves


@dataclass(frozen=True)
class Read:
    """One thing a declared path reads: `key` is its key in the `inputs` of a built line (the path, and the target for a read of an
    address or of content), `targets` the entries read, `values` what a read of fields found."""

    key: str
    how: How
    targets: tuple[Address, ...]
    values: tuple[object, ...] = ()
    fields: tuple[str, ...] = ()


def passes(kind: Kind) -> bool:
    """A change goes on through an entry of this kind: it has no code unit of its own, and is built by what reads it."""
    return kind.tracked is Track.CARRIED


def reads(links: LinkIndex, address: Address, path: Hops) -> list[Read]:
    """What the entry reads along one declared input path: for a path that reaches entries, one read of each entry reached (its
    content, or its address or id); for a path of values, one read of the values that are set. Nothing read: nothing."""
    reached, values = links.walk(address, path)
    start = " ".join(path[:-1]) if path and path[-1].startswith(DERIVED) else " ".join(path)
    if path and path[-1] in (ID, ADDRESS, CONTENT):
        how = How.CONTENT if path[-1] == CONTENT else How.ADDRESS
        return [Read(f"{start} {item}", how, (item,)) for item in sorted(reached)]
    found = tuple(value for value in values if value is not None)
    field = path[-1][len(VALUE) :] if path and path[-1].startswith(VALUE) else ""
    return [Read(start, How.FIELDS, tuple(sorted(reached)), found, (field,) if field else ())] if found else []


@dataclass(frozen=True)
class Reader:
    """An entry that reads another, through the key of its built line."""

    address: Address
    key: str
    how: How
    fields: tuple[str, ...] = ()


def index(reads_of: Mapping[Address, list[Read]]) -> dict[Address, list[Reader]]:
    """Every tracked entry's reads, turned around: who reads each entry. Built once per snapshot (`Snapshot.reader_index`)."""
    found: dict[Address, list[Reader]] = {}
    for address in sorted(reads_of):
        for read in reads_of[address]:
            for target in read.targets:
                found.setdefault(target, []).append(Reader(address, read.key, read.how, read.fields))
    return found
