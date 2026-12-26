"""A second load of the working copy within one command: unchanged files are read and compared, not parsed again."""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import TYPE_CHECKING, Protocol
lazy from pathlib import Path

if TYPE_CHECKING:
    from collections.abc import Mapping, Sized

    from ogy.entries.model import Record
    from ogy.events.history import History


class Loadable(Protocol):
    """The parts of a snapshot a load fills, and the envelope it read them under."""

    entries: dict[str, Record]
    subjects: dict[str, Record]
    history: History
    forks: dict[str, tuple[str, ...]]
    reserved_ids: frozenset[str]
    reserved_parts: frozenset[tuple[str, str]]
    parsed: Parsed | None
    unmerged: frozenset[str]

    @property
    def errors(self) -> Sized: ...

    @property
    def context(self) -> object: ...


@dataclass(frozen=True)
class Parsed:
    """What one clean load made of the bytes it read; nothing later done to its snapshot changes this."""

    files: Mapping[Path, bytes]
    context: object
    entries: Mapping[str, Record]
    subjects: Mapping[str, Record]
    history: History
    forks: Mapping[str, tuple[str, ...]]
    reserved_ids: frozenset[str]
    reserved_parts: frozenset[tuple[str, str]]

    def __deepcopy__(self, memo: dict[int, object]) -> Parsed:
        """A copy of a snapshot shares what was parsed: it is compared by bytes and never written to."""
        return self


def remember(snapshot: Loadable, files: dict[Path, bytes]) -> None:
    if not snapshot.errors and not snapshot.unmerged:  # what stood in came from Git's index, which these bytes do not show
        snapshot.parsed = Parsed(
            MappingProxyType(files),
            snapshot.context,
            MappingProxyType(dict(snapshot.entries)),
            MappingProxyType(dict(snapshot.subjects)),
            snapshot.history,
            MappingProxyType(dict(snapshot.forks)),
            snapshot.reserved_ids,
            snapshot.reserved_parts,
        )


def reuse(snapshot: Loadable, known: Loadable | None, files: dict[Path, bytes]) -> bool:
    """Fill `snapshot` from what `known` parsed when both read the same bytes under the same base; else leave it empty."""
    parsed = known.parsed if known is not None else None
    if parsed is None or parsed.context != snapshot.context or parsed.files != files:
        return False
    snapshot.entries, snapshot.subjects = dict(parsed.entries), dict(parsed.subjects)
    snapshot.history, snapshot.forks = parsed.history, dict(parsed.forks)
    snapshot.reserved_ids, snapshot.reserved_parts = parsed.reserved_ids, parsed.reserved_parts
    snapshot.parsed = parsed
    return True
