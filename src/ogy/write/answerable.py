"""Discover possible prescription targets through the shared option binding machinery."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from ogy.entries.field_fills import bind_options
from ogy.entries.records import thaw_value
from ogy.entries.values import binding_marker

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.entries.model import Record


class Events(Protocol):
    @property
    def events(self) -> Mapping[str, Record]: ...


class Snapshot(Protocol):
    @property
    def entries(self) -> Mapping[str, Record]: ...

    @property
    def history(self) -> Events: ...


def answerable(snapshot: Snapshot) -> frozenset[str] | None:
    """Return named targets, or None when an unresolved whole-map fill can name any target.

    Targets of retained answers (pending ones too) stay answerable after their option is edited or removed.
    """
    targets: set[str] = {
        target
        for event in snapshot.history.events.values()
        if event.text("operation") == "answer"
        for target in event.child("before").data
        if target != event.child("choice").text("decision")
    }
    for entry in snapshot.entries.values():
        if entry.text("kind") != "decision":
            continue
        for option in bind_options(entry, {}):
            effects = thaw_value(option.sets())
            if binding_marker(effects) is not None:
                return None
            if isinstance(effects, dict):
                targets.update(effects)
    return frozenset(target for target in targets if not target.startswith("decision/"))  # a decision is observed, not edited around
