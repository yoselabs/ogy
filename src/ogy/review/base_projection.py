"""Rebuild affected targets from independent content and surviving prescriptions."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.effective.assignments import effective_answers, prescriptions, reconstruct_options
from ogy.effective.candidates import option_snapshot, without_parts
from ogy.entries.identities import collision_key
from ogy.entries.model import Record, Value, parse_fields, record_data
from ogy.entries.schema import IDENTITY
from ogy.entries.values import same_literal
from ogy.events.history_events import require

if TYPE_CHECKING:
    from ogy.entries.qualified_ids import PartKey
    from ogy.events.history import History
    from ogy.storage.snapshot import Snapshot


def require_bases(snapshot: Snapshot, targets: set[str]) -> None:
    answered = {item.target for item in prescriptions(snapshot)}
    for target in sorted(targets & answered):
        require(
            snapshot.history.head(target, snapshot.entries) is not None,
            f"answered target {target} has no stored independent base; it predates base tracking",
        )
    require_current_bases(snapshot, targets)


def require_current_bases(snapshot: Snapshot, targets: set[str]) -> None:
    based = {target for target in targets if snapshot.history.head(target, snapshot.entries) is not None}
    projected = projected_entries(snapshot, "", based, {})
    for target in sorted(based):
        contents: list[Value] = []
        for source in (snapshot, projected):
            entry = source.entries.get(target)
            data = None if entry is None else record_data(entry)
            contents.append(None if data is None else compared(target, data, snapshot.reserved_parts))
        require(
            same_literal(contents[0], contents[1]),
            f"{target}: content changed outside the chain (a merge or edit not recorded as an event); nothing was changed",
        )


def compared(target: str, data: dict[str, Value], reserved: frozenset[PartKey]) -> dict[str, Value]:
    """What two readings of an entry must agree on: a collection that removals left empty is the same as no collection."""
    emptied = {scope for scope, _ in reserved}
    return {name: value for name, value in data.items() if name not in IDENTITY and not (value == {} and f"{target}#{name}" in emptied)}


def require_incoming_bases(snapshot: Snapshot, history: History) -> None:
    for key, event in history.events.items():
        if key not in snapshot.history.events:
            targets = event.child("before").data if event.text("operation") == "answer" else event.child("base").data
            require_bases(snapshot, set(targets))


def projected_entries(snapshot: Snapshot, predecessor: str, targets: set[str], incoming: dict[str, Value]) -> Snapshot:
    fields = [item for item in prescriptions(snapshot) if item.answer != predecessor and item.target in targets]
    needed = {item.target for item in fields if isinstance(item.value, dict)} | {
        target for target, patch in incoming.items() if isinstance(patch, dict)
    }
    entries = dict(snapshot.entries)
    for target in sorted(targets):
        current = snapshot.history.head(target, snapshot.entries)
        if current is None:
            continue
        _, base = current
        live = entries.get(target)
        if live is None and collision_key(target.partition("/")[2]) in snapshot.reserved_ids:
            continue  # removed: rebuilding from the base never brings it back
        identity = {key: value for key, value in record_data(live).items() if key in IDENTITY} if live is not None else {}
        if isinstance(base, dict):
            data = parse_fields({**base, **identity}, target.partition("/")[0])
            entries[target] = Record(without_parts(target, data, record_data(live) if live else {}, snapshot.reserved_parts))
        elif target in needed and live is not None:
            entries[target] = Record(identity)
        else:
            entries.pop(target, None)
    projected = snapshot.derive(entries, targets)
    remaining = tuple(answer for answer in effective_answers(snapshot) if answer.id != predecessor)
    for owner, option in reconstruct_options(remaining, fields, only_setting=True):
        projected = option_snapshot(projected, option, owner)
    return projected
