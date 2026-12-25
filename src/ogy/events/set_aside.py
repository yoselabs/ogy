"""Events a resolve set aside: stored for ever, counted by nothing."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.events.history_chain import ancestry
from ogy.events.history_events import require

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.entries.model import Record


def order(events: Mapping[str, Record]) -> dict[str, list[str]]:
    """Each event to the events it follows or supersedes, on any target."""
    return {
        key: [edge.text("event") for name in ("follows", "supersedes") for edge in event.records(name)] for key, event in events.items()
    }


def set_aside(events: Mapping[str, Record]) -> frozenset[str]:
    """What the resolves in force set aside, latest first: a resolve that is itself set aside by a later one decides nothing."""
    resolves = {key: event for key, event in events.items() if event.text("operation") == "resolve"}
    if not resolves:
        return frozenset()
    parents = order(events)
    aside: set[str] = set()
    for key in sorted(resolves, key=lambda name: (-len(ancestry(parents, name)), name)):
        if key not in aside:
            aside.update(resolves[key].child("resolve").strings("discarded"))
    return frozenset(aside)


def validate_resolves(events: Mapping[str, Record]) -> None:
    """A resolve sets aside only what its other tips lead from and the kept tip does not."""
    parents = order(events)
    for key, event in events.items():
        if event.text("operation") != "resolve":
            continue
        claim = event.child("resolve")
        keep, tips, discarded = claim.text("keep"), claim.strings("tips"), set(claim.strings("discarded"))
        require(set(tips) | discarded <= events.keys(), f"resolve {key} names an event that is not in the history")
        kept = ancestry(parents, keep)
        lost = {name for tip in tips if tip != keep for name in ancestry(parents, tip)} - kept
        require(discarded <= lost, f"resolve {key} sets aside events that are not on a discarded line")
