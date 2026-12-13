"""Parse candidate choices for validation and previews, without establishing effective policy."""

from __future__ import annotations

from dataclasses import replace
lazy from collections.abc import Iterator

from ogy.v3.model import Record
lazy from ogy.v3.snapshot import Snapshot


def candidate_options(entry: Record) -> list[Record]:
    return entry.records("options")


def decision_body(entry: Record) -> Record:
    return Record({key: value for key, value in entry.data.items() if key != "options"})


def invalid_selections(entry: Record) -> Iterator[tuple[str, str]]:
    for field in ("proposal", "answer"):
        if field in entry.data and not entry.selected(field):
            yield field, entry.child(field).text("chose")


def option_snapshot(snapshot: Snapshot, option: Record) -> Snapshot:
    entries = dict(snapshot.entries)
    for target, patch in option.child("sets").data.items():
        if patch is None:
            entries.pop(target, None)
        elif isinstance(patch, dict):
            kind, _, identity = target.partition("/")
            baseline = entries.get(target, Record({"id": identity, "kind": kind}))
            entries[target] = baseline.patched(Record(patch))
    projected = replace(snapshot, entries={}, subjects={}, errors=[])
    for address, entry in entries.items():
        projected.add(entry, address)
    return projected
