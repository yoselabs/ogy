"""Removed identities are a view of immutable operation transitions, never a ledger."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from ogy.entries.qualified_ids import retired_keys
from ogy.events.history_events import references
from ogy.events.set_aside import restored

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

    from ogy.entries.model import Record, Value


class History(Protocol):
    """What the loss calculations read of the retained history (the history module imports them, never the reverse)."""

    @property
    def memo(self) -> dict[object, object]: ...

    @property
    def self_contained(self) -> bool: ...

    @property
    def set_aside(self) -> frozenset[str]: ...

    @property
    def events(self) -> Mapping[str, Record]: ...

    @property
    def stored_events(self) -> Mapping[str, Record]: ...

    def ancestors(self) -> Mapping[str, frozenset[str]]: ...

    def retained(self, address: str, ref: str) -> Record | None: ...

    def resolve(self, address: str, ref: str, entries: Mapping[str, Record]) -> dict[str, Value]: ...

    def event_references(self, key: str) -> tuple[dict[str, Value], dict[str, Value]]: ...

    def reviewed_option(self, event: Record, entries: Mapping[str, Record]) -> Record: ...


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
