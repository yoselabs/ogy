"""Connected decisions and effects whose history cannot select an answer."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.entries.model import Record


class Events(Protocol):
    @property
    def events(self) -> Mapping[str, Record]: ...


class Snapshot(Protocol):
    @property
    def history(self) -> Events: ...

    @property
    def forks(self) -> dict[str, tuple[str, ...]]: ...


def implicated(snapshot: Snapshot) -> tuple[set[str], set[str]]:
    """Close forks over answer decisions and all their effects, including earlier answers."""
    if not snapshot.forks:
        return set(), set()
    targets = set(snapshot.forks)
    events = {key for keys in snapshot.forks.values() for key in keys}
    changed = True
    while changed:
        previous = (len(targets), len(events))
        for key, event in snapshot.history.events.items():
            addresses = set(event.child("before").data)
            decision = event.child("choice").text("decision")
            if decision:
                addresses.add(decision)
            delegated = event.text("delegated") if event.has("delegated") else ""
            if key in events or (event.text("operation") == "answer" and (targets & addresses or delegated in events)):
                events.add(key)
                targets.update(addresses)
        changed = previous != (len(targets), len(events))
    return targets, events


def clash_line(target: str) -> str:
    """The words `check` and `review` use for what `ogy resolve` asks about."""
    return f"clash on {target}: changes never met; nothing else moves until this is settled with ogy resolve"


def fork_lines(snapshot: Snapshot) -> list[str]:
    return [clash_line(target) for target in sorted(snapshot.forks)]
