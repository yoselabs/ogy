"""Inspected operations retain losses through the single durable event writer."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.assignments import prescribed_fields
from ogy.v3.fingerprints import fingerprint
from ogy.v3.history_events import new_event, references
from ogy.v3.model import record_data, same_literal, shape_error
from ogy.v3.qualified_ids import part_keys

if TYPE_CHECKING:
    from ogy.v3.allocation import BatchMember
    from ogy.v3.snapshot import Snapshot
    from ogy.v3.values import Value


def operation_patch(operation: str, value: dict[str, Value]) -> tuple[dict[str, Value], str]:
    patch = value[operation]
    if not isinstance(patch, dict):
        shape_error("operation fields must be a mapping", operation)
    reason = patch.get("reason") if operation == "withdraw" else value.get("reason", "")
    if not isinstance(reason, str) or (operation in {"withdraw", "convert"} and not reason.strip()):
        shape_error("withdrawal or conversion requires a nonempty reason", "reason")
    if operation == "withdraw":
        if set(patch) != {"reason"} or "reason" in value or "fills" in value:
            shape_error("withdraw requires only reason", "withdraw")
        return {}, reason
    if operation == "move" and set(patch) != {"area"}:
        shape_error("move changes only area placement", "move")
    return patch, reason


def lost_keys(source: Snapshot, candidate: Snapshot, address: str) -> set[tuple[str, str]]:
    before, after = source.entries.get(address), candidate.entries.get(address)
    if before is None:
        return set()
    keys = part_keys(record_data(before), before.text("kind"), address, effects=False)
    return keys - (part_keys(record_data(after), after.text("kind"), address, effects=False) if after else set())


def preview_losses(source: Snapshot, candidate: Snapshot, members: tuple[BatchMember, ...]) -> dict[str, Value]:
    """List the exact displaced values before a withdrawal or conversion is saved."""
    return {
        member.address: {
            "operation": member.operation,
            "reason": member.reason or "unknown",
            "before": record_data(source.entries[member.address]),
            "after": record_data(candidate.entries[member.address]) if member.address in candidate.entries else None,
        }
        for member in members
        if member.address in source.entries
        and (member.operation in {"withdraw", "convert"} or lost_keys(source, candidate, member.address))
    }


def changed_fields(before: Value, after: Value) -> list[Value]:
    """Use the prescription owner's field boundaries; untouched prescriptions survive."""
    old, new = dict(prescribed_fields(before)), dict(prescribed_fields(after))
    paths: list[Value] = []
    for path in sorted(old.keys() | new.keys()):
        if (path in old) != (path in new) or not same_literal(old.get(path), new.get(path)):
            if not path:
                return []  # Whole-entry loss.
            paths.append([*path])
    return paths


def operation_events(source: Snapshot, candidate: Snapshot, members: tuple[BatchMember, ...]) -> dict[str, Value]:
    """Ordinary draft edits need no archive; losses and conversions do."""
    events: dict[str, Value] = {}
    for member in members:
        address = member.address
        operation = "convert" if member.operation == "convert" else "remove"
        if member.operation not in {"withdraw", "convert"} and not lost_keys(source, candidate, address):
            continue
        before, after = source.entries.get(address), candidate.entries.get(address)
        before_data, after_data = record_data(before) if before else None, record_data(after) if after else None
        if same_literal(before_data, after_data):
            continue  # Only semantic conversions need a durable account.
        fields = changed_fields(before_data, after_data)
        supersedes: list[Value] = [
            {"event": key, "target": address, "fields": fields}
            for key, event in source.history.events.items()
            if address in references(event.value("after"))
        ]
        key, event = new_event(
            {
                "operation": operation,
                "where": "unknown",
                "by": "agent",
                "reason": member.reason or "unknown",
                "before": {address: fingerprint(before_data) if before else None},
                "after": {address: fingerprint(after_data) if after else None},
                "supersedes": supersedes,
            }
        )
        events[key] = record_data(event)
    return events
