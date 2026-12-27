"""Which lost identities are out of the base, and which one change of answer may bring back (ogy-hsyb3).

An id or a named part is never given to anything new. The one return is the same identity: what a decision's own answer created,
and a later change of that answer undid, comes back when the decision chooses the option that had it. What an option removed by
`null`, a put or a withdrawal took, stays out."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, cast

from ogy.entries.identities import collision_key
from ogy.entries.model import record_data
from ogy.entries.qualified_ids import entry_keys
from ogy.events.history_moves import move_aliases
from ogy.events.reservations import retirements
from ogy.events.same_answer import same_answer

if TYPE_CHECKING:
    from collections.abc import Iterable

    from ogy.entries.model import Record, Value
    from ogy.entries.qualified_ids import PartKey
    from ogy.events.reservations import History


@dataclass(frozen=True)
class Loss:
    """One effective event that took an identity away, with the content of its entry before."""

    event: str
    address: str
    old: dict[str, Value]
    decision: str = ""  # of an answer event; empty for every other operation
    option: str = ""
    undone: bool = False  # the decision's own change of answer took back what it had created


@dataclass
class Losses:
    """Every loss and every answer that held or created a lost identity."""

    losses: dict[PartKey, list[Loss]] = field(default_factory=dict)
    created: dict[tuple[str, PartKey], set[str]] = field(default_factory=dict)  # (decision, key) -> creating answer events
    held: dict[tuple[str, PartKey], set[str]] = field(default_factory=dict)  # (decision, key) -> options whose answers had it
    out: frozenset[PartKey] = frozenset()

    def makers(self, key: PartKey) -> frozenset[str]:
        """Every decision some answer of which created `key`: two only where two questions were born apart and merged."""
        return frozenset(decision for decision, identity in self.created if identity == key)

    def returnable(self, key: PartKey) -> frozenset[str]:
        """The decisions whose change of answer may bring `key` back: the one that alone took it back, or every question that
        creates it when only such changes took it. Empty when nothing may."""
        losses = self.losses.get(key, [])
        if not losses or not all(loss.undone for loss in losses):
            return frozenset()
        deciders = frozenset(loss.decision for loss in losses)
        makers = self.makers(key)
        if len(makers) > 1 and deciders <= makers:
            return makers
        return deciders if len(deciders) == 1 else frozenset()


def nulled(history: History, key: str, entries: dict[str, Record], address: str, part: PartKey) -> bool:
    """Whether the option an answer chose removes this identity itself: a `null` at it or above it."""
    sets = record_data(history.reviewed_option(history.events[key], entries)).get("sets")
    if not isinstance(sets, dict) or address not in sets:
        return False
    patch = sets[address]
    scope, identity = part
    if patch is None or scope == "entries" or not isinstance(patch, dict):
        return patch is None
    name, *nested = scope.removeprefix(f"{address}#").split("/")
    value = patch.get(name)
    return name in patch and (value is None or (not nested and isinstance(value, dict) and identity in value and value[identity] is None))


def loss_ledger(history: History, entries: dict[str, Record]) -> Losses:
    """One pass over the history. Kept on a self-contained one: a check asks again for every candidate snapshot."""
    if not history.self_contained:
        return build(history, entries)
    if (found := history.memo.get("ledger")) is None:
        found = history.memo["ledger"] = build(history, entries)
    return cast("Losses", found)


def build(history: History, entries: dict[str, Record]) -> Losses:
    result = Losses()
    found = list(retirements(history, entries))
    # Only what an answer took away can come back: without one, no answer needs reading.
    if lost := {key for event, _, _, retired in found if history.events[event].text("operation") == "answer" for key in retired}:
        record_answers(history, entries, result, lost)
    for event_id, address, old, retired in found:
        event = history.events[event_id]
        decision = event.child("choice").text("decision") if event.text("operation") == "answer" else ""
        option = event.child("choice").text("option") if decision else ""
        if decision:
            carry_parts(result, decision, address, retired)
        for key in retired:
            undone = bool(decision) and (decision, key) in result.created and not nulled(history, event_id, entries, address, key)
            result.losses.setdefault(key, []).append(Loss(event_id, address, old, decision, option, undone))
    live = {("entries", collision_key(address.partition("/")[2])) for address in entries}
    result.out = frozenset(key for key in result.losses if stays_out(history, result, key, live))
    return result


def given_twice(history: History, first: str, other: str) -> bool:
    """Whether two answers are one answer given twice: neither saw the other, and `same_answer`."""
    seen = history.ancestors()
    if first in seen[other] or other in seen[first]:
        return False

    def read(address: str, ref: str) -> dict[str, Value] | None:
        saved = history.retained(address, ref)
        return None if saved is None else record_data(saved)

    return len({same_answer(history.events[key], read, history.events) for key in (first, other)}) == 1


def counted(history: History, events: Iterable[str]) -> int:
    """How many answers `events` are: one given twice is one, whether it created or took away."""
    kept = sorted(set(events) - history.set_aside)
    return sum(not any(given_twice(history, other, event) for other in kept[:number]) for number, event in enumerate(kept))


def stays_out(history: History, result: Losses, key: PartKey, live: set[PartKey]) -> bool:
    """Out unless its decision created it more often than it was lost; a removal a settlement set aside counts on neither side.
    Where counting cannot pair creations with losses (two questions create one entry, or a settlement set a creation aside), the
    base itself says whether an entry is back: the person chose."""
    if not (owners := result.returnable(key)):
        return True
    [owner] = owners if len(owners) == 1 else [min(owners)]
    events = result.created[owner, key]
    if key[0] == "entries" and (len(owners) > 1 or events & history.set_aside):
        return key not in live
    return counted(history, events) <= counted(history, (loss.event for loss in result.losses[key]))


def carry_parts(result: Losses, decision: str, address: str, retired: set[PartKey]) -> None:
    """A part added by hand to an entry a decision created leaves with that entry, and comes back with it."""
    entry = ("entries", collision_key(address.partition("/")[2]))
    if entry not in retired or (decision, entry) not in result.created:
        return
    for key in retired - {entry}:
        if (decision, key) not in result.created:
            result.created[decision, key] = set(result.created[decision, entry])
            result.held[decision, key] = set(result.held[decision, entry])


def record_answers(history: History, entries: dict[str, Record], result: Losses, lost: set[PartKey]) -> None:
    """Which effective answers held, saw or created each of the `lost` identities."""
    for event_id, event in history.events.items():
        if event.text("operation") != "answer" or event.text("condition") == "pending":
            continue
        decision, option = event.child("choice").text("decision"), event.child("choice").text("option")
        before, after = history.event_references(event_id)
        for address, ref in after.items():
            earlier = before.get(address)
            old = entry_keys(address, history.resolve(address, earlier, entries)) if isinstance(earlier, str) else set()
            new = entry_keys(address, history.resolve(address, ref, entries)) if isinstance(ref, str) else set()
            for key in lost & (old | new):
                if key in new:
                    result.held.setdefault((decision, key), set()).add(option)
                    if key not in old:
                        result.created.setdefault((decision, key), set()).add(event_id)


def verdict(history: History, entries: dict[str, Record], decision: str, option: str) -> tuple[frozenset[PartKey], frozenset[PartKey]]:
    """For one option of one decision: the identities it brings back, and those it leaves out because its own answers removed
    them. What something else removed is neither: writing into it is refused."""
    found = loss_ledger(history, entries)
    back = frozenset(key for key in found.out if decision in found.returnable(key) and option in found.held.get((decision, key), ()))
    own = {key for key in found.out if any(loss.decision == decision for loss in found.losses[key])}
    return back, frozenset(own) - back


def removed_identities(history: History, entries: dict[str, Record]) -> tuple[frozenset[str], frozenset[tuple[str, str]]]:
    """The reserved entry ids and named parts: every one out of the base now, and every id a move left behind."""
    if history.self_contained and (kept := history.memo.get("removed")) is not None:
        return cast("tuple[frozenset[str], frozenset[tuple[str, str]]]", kept)
    keys = loss_ledger(history, entries).out
    moved = {origin.partition("/")[2] for origin in move_aliases(history.stored_events)}  # a moved-from id is never given out again
    removed = history.memo["removed"] = (
        frozenset({identity for scope, identity in keys if scope == "entries"} | moved),
        frozenset(key for key in keys if key[0] != "entries"),
    )
    return removed


def legal_returns(found: Losses, key: PartKey, removed: str) -> set[str]:
    """The answer events that may follow the loss of `key` in `removed` with it present again. A later, permanent loss does not
    void an earlier return."""
    makers = found.makers(key)
    return {
        event
        for loss in found.losses.get(key, ())
        if loss.event == removed and loss.undone
        for decision in (makers if len(makers) > 1 and loss.decision in makers else (loss.decision,))
        for event in found.created.get((decision, key), ())
    }
