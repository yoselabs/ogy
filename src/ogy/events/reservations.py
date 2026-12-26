"""Removed identities are a view of immutable operation transitions, never a ledger."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from ogy.entries.qualified_ids import retired_keys
from ogy.events.history_events import references
from ogy.events.history_moves import move_aliases
from ogy.events.set_aside import restored

if TYPE_CHECKING:
    from collections.abc import Iterator

    from ogy.entries.model import Record, Value
    from ogy.events.history import History


def transitions(history: History, entries: dict[str, Record]) -> Iterator[tuple[str, str, dict[str, Value], dict[str, Value] | None]]:
    """(event, address, content before, content after or None) for every target of each effective event that had content before."""
    for key, event in history.events.items():
        if event.text("condition") == "pending":
            continue
        afters = references(event.value("after"))
        for address, ref in references(event.value("before")).items():
            if not isinstance(ref, str):
                continue
            after = afters[address]
            yield (
                key,
                address,
                history.resolve(address, ref, entries),
                history.resolve(address, after, entries) if isinstance(after, str) else None,
            )


def retirements(history: History, entries: dict[str, Record]) -> Iterator[tuple[str, str, dict[str, Value], set[tuple[str, str]]]]:
    """The one loss calculation: (event, address, content before, retired keys) for each effective transition that loses identities."""
    back = restored(history.events, history.set_aside, lambda address, ref: history.resolve(address, ref, entries))
    for key, address, old, new in transitions(history, entries):
        if retired := {identity for identity in retired_keys(address, old, new) if (key, identity) not in back}:
            yield key, address, old, retired


def removed_identities(history: History, entries: dict[str, Record]) -> tuple[frozenset[str], frozenset[tuple[str, str]]]:
    """Kept on a self-contained History: a check asks again for every candidate snapshot of the same events."""
    if not history.self_contained:
        return build_removed_identities(history, entries)
    found = history.memo.get("removed")
    if found is None:
        found = history.memo["removed"] = build_removed_identities(history, entries)
    return cast("tuple[frozenset[str], frozenset[tuple[str, str]]]", found)


def build_removed_identities(history: History, entries: dict[str, Record]) -> tuple[frozenset[str], frozenset[tuple[str, str]]]:
    keys = {key for _, _, _, retired in retirements(history, entries) for key in retired}
    moved = {origin.partition("/")[2] for origin in move_aliases(history.stored_events)}  # a moved-from id is never given out again
    return frozenset({identity for scope, identity in keys if scope == "entries"} | moved), frozenset(
        key for key in keys if key[0] != "entries"
    )
