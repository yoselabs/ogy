"""Parse candidate choices for validation and previews, without establishing effective policy."""

from __future__ import annotations

from dataclasses import replace
lazy from collections.abc import Iterator

from ogy.v3.identities import collision_key
from ogy.v3.model import Record
from ogy.v3.records import thaw_value
lazy from ogy.v3.snapshot import LoadError, Snapshot


def candidate_options(entry: Record) -> list[Record]:
    return list(entry.options())


def candidate_projections(snapshot: Snapshot) -> Iterator[tuple[str, Record]]:
    for owner, entry in snapshot.entries.items():
        if entry.text("kind") == "decision":
            for option in candidate_options(entry):
                yield owner, option


def candidate_answer(entry: Record) -> Record:
    """Inspect candidate assent for integrity validation, without activating a choice."""
    return entry.answer()


def proposal_options(entry: Record) -> list[Record]:
    """Inspect a candidate proposal without establishing an effective choice."""
    return entry.selected("proposal")


def decision_body(entry: Record) -> Record:
    return Record({key: value for key, value in entry.data.items() if key != "options"})


def invalid_selections(entry: Record) -> Iterator[tuple[str, str]]:
    for field in ("proposal", "answer"):
        if entry.has(field) and not entry.selected(field):
            yield field, (entry.answer() if field == "answer" else entry.child(field)).text("chose")


def option_snapshot(snapshot: Snapshot, option: Record) -> Snapshot:
    entries = dict(snapshot.entries)
    errors = []
    effects = thaw_value(option.sets())
    reserved = set(snapshot.reserved_ids)
    for target, patch in effects.items() if isinstance(effects, dict) else ():
        if patch is None:
            if target in entries:
                entries.pop(target)
                reserved.add(collision_key(target.partition("/")[2]))
        elif isinstance(patch, dict):
            kind, _, identity = target.partition("/")
            baseline = entries.get(target, Record({"id": identity, "kind": kind}))
            # Creates need placement; existing identities are never assigned by an option.
            errors.extend(
                LoadError(target, f"{key} cannot be written through sets", key)
                for key in {"id", "kind", "area"} & patch.keys()
                if target in entries or key != "area"
            )
            entries[target] = baseline.patched(Record(patch))
    projected = replace(snapshot, entries={}, subjects={}, errors=errors, reserved_ids=frozenset(reserved))
    for address, entry in entries.items():
        projected.add(entry, address)
    return projected
