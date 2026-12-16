"""Discover possible prescription targets through the shared option binding machinery."""

from __future__ import annotations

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


def answerable(snapshot: Snapshot) -> frozenset[str] | None:
    """Return the entries whose independent edits need evidence, or None when an unresolved whole-map fill can name any entry.

    Targets of retained answers (pending ones too) stay answerable after their option is edited or removed. A decision is
    covered like any entry, but an answer only observes its own decision, so that one is not evidence.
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
    return frozenset(targets)
