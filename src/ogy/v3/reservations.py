"""Removed identities are a view of immutable operation transitions, never a ledger."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.history_events import references
from ogy.v3.qualified_ids import retired_keys

if TYPE_CHECKING:
    from ogy.v3.history import History
    from ogy.v3.model import Record


def removed_identities(history: History, entries: dict[str, Record]) -> tuple[frozenset[str], frozenset[tuple[str, str]]]:
    keys: set[tuple[str, str]] = set()
    for event in history.events.values():
        if event.text("condition") == "pending":
            continue
        afters = references(event.value("after"))
        for address, ref in references(event.value("before")).items():
            if not isinstance(ref, str):
                continue
            after = afters[address]
            old = history.resolve(address, ref, entries)
            new = history.resolve(address, after, entries) if isinstance(after, str) else None
            keys.update(retired_keys(address, old, new))
    return frozenset(identity for scope, identity in keys if scope == "entries"), frozenset(key for key in keys if key[0] != "entries")
