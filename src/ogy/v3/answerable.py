"""Discover possible prescription targets through the shared option binding machinery."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from ogy.v3.field_fills import bind_options
from ogy.v3.records import thaw_value
from ogy.v3.values import binding_marker

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.v3.model import Record


class Snapshot(Protocol):
    @property
    def entries(self) -> Mapping[str, Record]: ...


def answerable(snapshot: Snapshot) -> frozenset[str] | None:
    """Return named targets, or None when an unresolved whole-map fill can name any target."""
    targets: set[str] = set()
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
