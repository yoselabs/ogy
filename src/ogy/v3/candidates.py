"""Parse candidate choices for validation and previews, without establishing effective policy."""

from __future__ import annotations

from dataclasses import dataclass, replace
lazy from collections.abc import Callable, Iterator

from ogy.v3.identities import collision_key
from ogy.v3.model import EffectiveAnswer, Record, read_answers, record_data, same_literal
from ogy.v3.records import thaw_value
lazy from ogy.v3.snapshot import LoadError, Snapshot


def candidate_options(entry: Record) -> list[Record]:
    return list(entry.options())


def selected_options(entry: Record) -> list[Record]:
    return entry.selected()


@dataclass(frozen=True)
class OptionProjection:
    """A candidate, or one answer's surviving prescription, with a stable traversal key."""

    owner: str
    option: Record
    answer: str | tuple[str, str] | None = None
    reviewed: bool = False

    @property
    def choice(self) -> tuple[str, str]:
        return self.owner, self.option.text("id")

    @property
    def key(self) -> tuple[str, str, str | tuple[str, str] | None]:
        return *self.choice, self.answer

    def same_effect(self, other: OptionProjection) -> bool:
        return self.choice == other.choice and same_literal(thaw_value(self.option.sets()), thaw_value(other.option.sets()))


def hypothetical_selection(snapshot: Snapshot, owner: str) -> Record | None:
    """Read a selection only when projection changed its original effect."""
    if owner not in snapshot.selection_origins:
        return None
    entry = snapshot.entries.get(owner)
    selected = selected_options(entry) if entry and entry.text("kind") == "decision" else []
    original = snapshot.selection_origins[owner]
    before = selected_options(original) if original else []
    if not selected or (before and OptionProjection(owner, selected[0]).same_effect(OptionProjection(owner, before[0]))):
        return None
    return selected[0]


def projection_steps(
    snapshot: Snapshot,
    sources: Callable[[Snapshot], Iterator[OptionProjection]],
    *,
    parent: Snapshot | None = None,
    applied: OptionProjection | None = None,
) -> Iterator[tuple[OptionProjection, Snapshot]]:
    """Project changed origins once per distinct resulting state, including identity reservations."""
    previous = {item.key: item for item in sources(parent)} if parent else {}
    emitted: dict[tuple[str, str], list[Snapshot]] = {}
    for item in sources(snapshot):
        earlier = previous.get(item.key)
        unchanged = item.reviewed if parent is None else earlier is not None and item.same_effect(earlier)
        if unchanged:
            continue
        before = parent if parent is not None and applied is not None and applied.choice == item.choice else snapshot
        projected = option_snapshot(before, item.option)
        if before is not snapshot and not same_projection(snapshot, projected):
            projected = option_snapshot(snapshot, item.option)
        if same_projection(snapshot, projected):
            projected = snapshot
        peers = emitted.setdefault(item.choice, [])
        if any(same_projection(projected, peer) for peer in peers):
            continue
        peers.append(projected)
        yield item, projected


def same_projection(left: Snapshot, right: Snapshot) -> bool:
    """Compare exactly the state an option can change; caches and derived subject indexes are excluded."""
    return (
        left.reserved_ids == right.reserved_ids
        and left.allocated_ids == right.allocated_ids
        and left.reserved_parts == right.reserved_parts
        and (
            {owner for owner, origin in left.selection_origins.items() if origin and origin.flag("mirror_withdrawn")}
            == {owner for owner, origin in right.selection_origins.items() if origin and origin.flag("mirror_withdrawn")}
        )
        and left.errors == right.errors
        and same_literal(
            {address: record_data(entry) for address, entry in left.entries.items()},
            {address: record_data(entry) for address, entry in right.entries.items()},
        )
    )


def candidate_answer(entry: Record) -> Record:
    """Inspect candidate assent for integrity validation, without activating a choice."""
    return entry.answer()


def proposal_options(entry: Record) -> list[Record]:
    """Inspect a candidate proposal without establishing an effective choice."""
    return entry.selected("proposal")


def decision_body(entry: Record) -> Record:
    return Record({key: value for key, value in entry.data.items() if key != "options"})


def reviewed_history(snapshot: Snapshot) -> tuple[EffectiveAnswer, ...]:
    """Read the original history for either encoding, retaining explicit pending answers."""
    if snapshot.reviewed_answers is not None:
        return snapshot.reviewed_answers
    return snapshot.answers if snapshot.answers is not None else read_answers(None, snapshot.entries)


def option_snapshot(snapshot: Snapshot, option: Record) -> Snapshot:
    entries = dict(snapshot.entries)
    errors = list(snapshot.errors)
    effects = thaw_value(option.sets())
    reserved = set(snapshot.reserved_ids)
    origins = dict(snapshot.selection_origins)
    evidence = reviewed_history(snapshot)
    for target, patch in effects.items() if isinstance(effects, dict) else ():
        kind, _, identity = target.partition("/")
        baseline = entries.get(target, Record({"id": identity, "kind": kind}))
        if kind == "decision" and target not in origins:
            # Candidate provenance is separate from reviewed history, including pre-existing differences.
            origins[target] = Record(
                {key: value for key, value in record_data(baseline).items() if key in {"options", "answer"}}, readonly=True
            )
        if patch is None:
            if target in entries:
                entries.pop(target)
                reserved.add(collision_key(target.partition("/")[2]))
        elif isinstance(patch, dict):
            # Creates need placement; existing identities are never assigned by an option.
            errors.extend(
                LoadError(target, f"{key} cannot be written through sets", key)
                for key in {"id", "kind", "area"} & patch.keys()
                if target in entries or key != "area"
            )
            entries[target] = baseline.patched(Record(patch))
        if kind == "decision" and (origin := origins.get(target)) is not None and origin.answer().text("chose"):
            after = entries.get(target, Record({}))
            if baseline.answer().text("chose") != after.answer().text("chose"):
                origins[target] = Record({**record_data(origin), "mirror_withdrawn": True}, readonly=True)
    projected = replace(
        snapshot,
        entries={},
        subjects={},
        errors=errors,
        reserved_ids=frozenset(reserved),
        reviewed_answers=evidence,
        selection_origins=origins,
        hypothetical=True,
    )
    for address, entry in entries.items():
        projected.add(entry, address)
    return projected
