"""Discover possible prescription targets through the shared option binding machinery."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

from ogy.v3.field_fills import bind_options
from ogy.v3.records import thaw_value
from ogy.v3.values import binding_marker

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.v3.model import Record


class Events(Protocol):
    @property
    def events(self) -> Mapping[str, Record]: ...


class Snapshot(Protocol):
    @property
    def entries(self) -> Mapping[str, Record]: ...

    @property
    def history(self) -> Events: ...


@dataclass(frozen=True)
class Answerable:
    """Entries whose independent edits need evidence: those an option names, those a retained answer touched, and, under an
    unresolved whole-map fill, every other entry that is not a decision (a decision is evidence only when an option names it)."""

    named: frozenset[str]
    wild: bool = False

    def covers(self, address: str) -> bool:
        return address in self.named or (self.wild and not address.startswith("decision/"))


def answerable(snapshot: Snapshot) -> Answerable:
    named: set[str] = set()
    wild = False
    for entry in snapshot.entries.values():
        if entry.text("kind") != "decision":
            continue
        for option in bind_options(entry, {}):
            effects = thaw_value(option.sets())
            wild |= binding_marker(effects) is not None
            if isinstance(effects, dict):
                named.update(effects)
    # A retained answer's targets stay evidence after its option is edited or removed; its own decision is only observed.
    named.update(
        target
        for event in snapshot.history.events.values()
        if event.text("operation") == "answer"
        for target in event.child("before").data
        if target != event.child("choice").text("decision") and not target.startswith("decision/")
    )
    return Answerable(frozenset(named), wild)
