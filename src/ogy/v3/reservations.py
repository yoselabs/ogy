"""Removed identities are a view of immutable operation transitions, never a ledger."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.history_events import references
from ogy.v3.identities import collision_key
from ogy.v3.qualified_ids import part_keys

if TYPE_CHECKING:
    from ogy.v3.history import History
    from ogy.v3.model import Record


def removed_identities(history: History, entries: dict[str, Record]) -> tuple[frozenset[str], frozenset[tuple[str, str]]]:
    identities: set[str] = set()
    parts: set[tuple[str, str]] = set()
    for event in history.events.values():
        if event.text("condition") == "pending":
            continue
        for address, ref in references(event.value("before")).items():
            if not isinstance(ref, str):
                continue
            after = references(event.value("after"))[address]
            old = history.resolve(address, ref, entries)
            new = history.resolve(address, after, entries) if isinstance(after, str) else {}
            kind, _, identity = address.partition("/")
            if after is None:
                identities.add(collision_key(identity))
            parts.update(part_keys(old, kind, address, effects=False) - part_keys(new, kind, address, effects=False))
    return frozenset(identities), frozenset(parts)
