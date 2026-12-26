"""A removed identity is present again only where history says so (ogy-hsyb3, ogy-9x9wu)."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple, Protocol

from ogy.entries.identities import collision_key
from ogy.entries.qualified_ids import entry_keys, part_address, retired_keys
from ogy.events.history_events import require
from ogy.events.returns import legal_returns, loss_ledger
from ogy.events.set_aside import had_again, put_back, restored

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from ogy.entries.model import Record, Value
    from ogy.events.reservations import History
    from ogy.events.returns import Losses


class Indexed(Protocol):
    """What the check reads of one indexed event."""

    @property
    def record(self) -> Record: ...

    @property
    def before(self) -> Mapping[str, Value]: ...

    @property
    def after(self) -> Mapping[str, Value]: ...


class Presence(NamedTuple):
    """One event holding one identity in the entry before or after it."""

    event: str
    in_after: bool
    identity: tuple[str, str]


def validate_retirements(history: History, entries: dict[str, Record], events: Mapping[str, Indexed], closure: dict[str, set[str]]) -> None:

    def images(address: str, ref: str) -> dict[str, Value]:
        return history.resolve(address, ref, entries)

    back, revived = restored(history.events, history.set_aside, images), put_back(history.events, images)
    retirements, presence = presences(events, images, back)
    require_absences(events, {identity for scope, identity in retirements if scope == "entries"})
    found: Losses | None = None  # built only for a presence that needs a legal return, and only once
    for identity, retired in sorted(retirements.items()):
        for event, in_after in sorted(presence[identity]):
            for removed in sorted(retired):
                if in_order(events[event].record, Presence(event, in_after, identity), removed, closure) or had_again(
                    history.events, closure, revived.get((removed, identity), set()), event
                ):
                    continue
                found = found or loss_ledger(history, entries)
                returns = legal_returns(found, identity, removed)
                require(
                    event != removed and any(v in closure[removed] and (event == v or event in closure[v]) for v in returns),
                    f"history resurrects retired identity {part_address(*identity)} in {event} after {removed}",
                )


def presences(
    events: Mapping[str, Indexed], images: Callable[[str, str], dict[str, Value]], back: frozenset[tuple[str, tuple[str, str]]]
) -> tuple[dict[tuple[str, str], set[str]], dict[tuple[str, str], set[tuple[str, bool]]]]:
    """(identity to the events that retired it, identity to each (event, after) that holds it)."""
    retirements: dict[tuple[str, str], set[str]] = {}
    presence: dict[tuple[str, str], set[tuple[str, bool]]] = {}
    for key, event in events.items():
        if event.record.text("condition") == "pending":
            continue
        for address, before in event.before.items():
            after = event.after[address]
            old = images(address, before) if isinstance(before, str) else None
            new = images(address, after) if isinstance(after, str) else None
            for identity in retired_keys(address, old, new):
                if (key, identity) not in back:
                    retirements.setdefault(identity, set()).add(key)
            for identity in entry_keys(address, old):
                presence.setdefault(identity, set()).add((key, False))
            for identity in entry_keys(address, new):
                presence.setdefault(identity, set()).add((key, True))
    return retirements, presence


def renamed_before(event: Record, removed: str, closure: dict[str, set[str]]) -> bool:
    """A move renames what its parents already held and nothing is ordered after it, so it brings nothing back when they all
    came before the removal."""
    parents = [edge.text("event") for edge in event.records("follows")]
    return event.text("operation") == "move" and bool(parents) and all(removed in closure[parent] for parent in parents)


def in_order(record: Record, held: Presence, removed: str, closure: dict[str, set[str]]) -> bool:
    """Whether an event holding an identity is consistent with `removed` having taken it, with nothing bringing it back."""
    if renamed_before(record, removed, closure):
        return True
    if held.event == removed:
        return not held.in_after
    # A part's removal is a field of one entry: a line that never saw it resurrects nothing, and the two merge or fork.
    apart = held.identity[0] != "entries" and held.event not in closure[removed]
    return apart or removed in closure[held.event]


def require_absences(events: Mapping[str, Indexed], removed: set[str]) -> None:
    """An effective answer names a target absent before and after only when something removed it: it stays out."""
    for event in events.values():
        if event.record.text("operation") != "answer" or event.record.text("condition") == "pending":
            continue
        for address, before in event.before.items():
            gone = before is None and event.after[address] is None
            require(not gone or collision_key(address.partition("/")[2]) in removed, f"answer target never existed: {address}")
