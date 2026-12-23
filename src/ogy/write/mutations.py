"""Inspected operations retain losses through the single durable event writer."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.effective.assignments import prescribed_fields, prescriptions
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import ShapeError, record_data, same_literal, shape_error
from ogy.entries.qualified_ids import retired_keys
from ogy.events.bases import operation_base
from ogy.events.history_chain import head
from ogy.events.history_events import new_event, references
from ogy.events.history_moves import move_aliases
from ogy.write.allocation import MemberError
from ogy.write.answerable import answerable

if TYPE_CHECKING:
    from ogy.entries.batch import BatchMember
    from ogy.entries.values import Value
    from ogy.storage.snapshot import Snapshot


def operation_patch(operation: str, value: dict[str, Value]) -> tuple[dict[str, Value], str]:
    patch = value[operation]
    if not isinstance(patch, dict):
        shape_error("operation fields must be a mapping", operation)
    reason = patch.get("reason") if operation == "withdraw" else value.get("reason", "")
    if not isinstance(reason, str):
        shape_error("reason must be text", "reason")
    reason = reason.strip()
    if operation in {"withdraw", "convert"} and not reason:
        shape_error("withdrawal or conversion requires a nonempty reason", "reason")
    if operation == "withdraw":
        if set(patch) != {"reason"} or "reason" in value or "fills" in value:
            shape_error("withdraw requires only reason", "withdraw")
        return {}, reason
    if operation == "move" and set(patch) != {"area"}:
        shape_error("move changes only area placement (an id move stands alone in its batch)", "move")
    return patch, reason


def lost_keys(source: Snapshot, candidate: Snapshot, address: str) -> set[tuple[str, str]]:
    before, after = source.entries.get(address), candidate.entries.get(address)
    if before is None:
        return set()
    return retired_keys(address, record_data(before), record_data(after) if after else None)


def reserve_losses(source: Snapshot, candidate: Snapshot) -> Snapshot:
    keys = {key for address in source.entries for key in lost_keys(source, candidate, address)}
    candidate.reserved_ids |= frozenset(identity for scope, identity in keys if scope == "entries")
    candidate.reserved_parts |= frozenset(key for key in keys if key[0] != "entries")
    return candidate


def require_placement_only(authored: dict[str, Value], projected: Snapshot, members: list[BatchMember]) -> None:
    after: dict[str, Value] = {address: record_data(entry) for address, entry in projected.entries.items()}
    if same_literal(authored, after):
        return
    changed = {address for address in authored.keys() | after.keys() if not same_literal(authored.get(address), after.get(address))}
    moves = [(index, member) for index, member in enumerate(members) if member.operation == "move"]
    index, member = min(moves, key=lambda pair: (pair[1].address not in changed, pair[1].address))
    error = ShapeError("move cannot preserve placement-only changes while an outstanding projection changes stored meaning", "area")
    raise MemberError(error, member, index)


def retained_targets(source: Snapshot, candidate: Snapshot, members: tuple[BatchMember, ...]) -> dict[str, BatchMember | None]:
    authored = {member.address: member for member in members}
    targets: dict[str, BatchMember | None] = {}
    for address in sorted(source.entries.keys() | authored.keys()):
        member = authored.get(address)
        if (member is not None and member.operation in {"withdraw", "convert"}) or lost_keys(source, candidate, address):
            targets[address] = member
    return targets


def preview_losses(source: Snapshot, candidate: Snapshot, members: tuple[BatchMember, ...]) -> dict[str, Value]:
    """List the exact displaced values before a withdrawal or conversion is saved; a moved entry is not displaced."""
    moved = move_aliases(candidate.history.stored_events)
    return {
        address: {
            "operation": member.operation if member else "remove",
            "reason": (member.reason if member else "") or "unknown",
            "before": record_data(source.entries[address]),
            "after": record_data(candidate.entries[address]) if address in candidate.entries else None,
        }
        for address, member in retained_targets(source, candidate, members).items()
        if address not in moved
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


def operation_events(
    source: Snapshot, candidate: Snapshot, members: tuple[BatchMember, ...], *, imported: frozenset[str] = frozenset()
) -> dict[str, Value]:
    """Retain losses, conversions and every independent change to a based target."""
    events: dict[str, Value] = {}
    targets = retained_targets(source, candidate, members)
    possible = [answerable(snapshot) for snapshot in (source, candidate)]
    eligible = {member.address for member in members if any(items is None or member.address in items for items in possible)}
    legacy = {item.target for item in prescriptions(source) if head(source.history.events, item.target) is None}
    initializes = eligible - legacy
    for member in members:
        if head(source.history.events, member.address) is not None or (member.address in initializes and member.operation != "move"):
            targets.setdefault(member.address, member)
    for address, member in targets.items():
        operation = "remove" if lost_keys(source, candidate, address) else "put"
        if member is not None and member.operation == "convert":
            operation = "convert"
        before, after = source.entries.get(address), candidate.entries.get(address)
        before_data, after_data = record_data(before) if before else None, record_data(after) if after else None
        if any(
            address in source.history.events[key].child("after").data
            and source.history.events[key].child("after").value(address) == (fingerprint(after_data) if after else None)
            for key in imported
        ):
            continue  # The imported transition already accounts for this after-image.
        if same_literal(before_data, after_data):
            continue  # Only semantic conversions need a durable account.
        fields = changed_fields(before_data, after_data)
        supersedes: list[Value] = [
            {"event": key, "target": address, "fields": fields}
            for key, event in source.history.events.items()
            if address in references(event.value("after"))
        ]
        key, event = new_event(
            operation_base(
                source,
                candidate,
                address,
                {
                    "operation": operation,
                    "where": "unknown",
                    "by": "agent",
                    "before": {address: fingerprint(before_data) if before else None},
                    "after": {address: fingerprint(after_data) if after else None},
                    "supersedes": supersedes if operation != "put" else [],
                    **({} if operation == "put" else {"reason": (member.reason if member else "") or "unknown"}),
                },
                initializes=address in initializes,
            )
        )
        events[key] = record_data(event)
    return events
