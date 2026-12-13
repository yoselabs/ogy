"""Pure R2 comparisons for batch-carried inspection records, without receipt authority."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from content_digest import digest

from ogy.v3.assignments import effective_content, projection_options
from ogy.v3.candidates import option_snapshot
from ogy.v3.identities import collision_key
from ogy.v3.links import Finding
from ogy.v3.model import Record, shape_error
from ogy.v3.rules import Rule
from ogy.v3.values import Unresolved, Value, is_missing, typed_literal

if TYPE_CHECKING:
    from ogy.v3.snapshot import Snapshot


def fingerprint(value: Value) -> str:
    """Canonical typed meaning, including unresolved markers distinct from literal text."""
    if isinstance(value, dict) and value.get("kind") == "decision" and isinstance(value.get("effective"), list):
        # Prescription traversal order is evidence history, not decision meaning.
        effective = value["effective"]
        if isinstance(effective, list):
            value = {**value, "effective": sorted(effective, key=fingerprint)}
    return digest(typed_literal(value), length=64)


def binding_value(snapshot: Snapshot, address: str, path: tuple[str, ...] = (), decision: str = "", option: str = "") -> Value:
    """Resolve a displayed field through the shared effective view, optionally in one projection."""
    if decision:
        selected = [item for owner, item in projection_options(snapshot) if owner == decision and item.text("id") == option]
        # Empty superseded answers add no binding alongside surviving prescriptions.
        selected = [item for item in selected if item.child("sets").data] or selected[:1]
        if len(selected) != 1:
            return Unresolved.MISSING
        snapshot = option_snapshot(snapshot, selected[0])
    value = effective_content(snapshot, address)
    for key in path:
        value = value.get(key, Unresolved.MISSING) if isinstance(value, dict) else Unresolved.MISSING
    return value


@dataclass(frozen=True)
class InspectedTarget:
    address: str
    seen: str


@dataclass(frozen=True)
class DisplayedBinding:
    address: str
    seen: str
    path: tuple[str, ...] = ()
    decision: str = ""
    option: str = ""


@dataclass(frozen=True)
class Inspection:
    targets: tuple[InspectedTarget, ...] = ()
    absent: tuple[str, ...] = ()
    bindings: tuple[DisplayedBinding, ...] = ()


def inspection_record(value: Value, fields: set[str]) -> Record:
    if not isinstance(value, dict) or set(value) - fields:
        shape_error("invalid inspection record fields", "inspection")
    return Record(value)


def read_inspection(value: Value) -> Inspection:
    record = inspection_record(value, {"targets", "absent", "bindings"})
    for key in ("targets", "absent", "bindings"):
        if key in record.data and not isinstance(record.value(key), list):
            shape_error("inspection collections must be lists", f"inspection.{key}")
    targets = []
    bindings = []
    for group in ("targets", "bindings"):
        items = record.value(group)
        for item in items if isinstance(items, list) else []:
            allowed = {"address", "seen"} | ({"path", "decision", "option"} if group == "bindings" else set())
            parsed = inspection_record(item, allowed)
            if not parsed.text("address"):
                shape_error("inspection requires an address", f"inspection.{group}.address")
            if "seen" in parsed.data and parsed.value("seen") is not None and not isinstance(parsed.value("seen"), str):
                shape_error("seen must be a fingerprint string", f"inspection.{group}.seen")
            if group == "targets":
                targets.append(InspectedTarget(parsed.text("address"), parsed.text("seen")))
                continue
            path = parsed.data.get("path", [])
            if not isinstance(path, list) or not all(isinstance(key, str) and key for key in path):
                shape_error("binding path must be mapping keys", "inspection.bindings.path")
            if any(key in parsed.data and not parsed.text(key) for key in ("decision", "option")) or bool(parsed.text("decision")) != bool(
                parsed.text("option")
            ):
                shape_error("binding projection needs both decision and option", "inspection.bindings")
            bindings.append(
                DisplayedBinding(
                    parsed.text("address"),
                    parsed.text("seen"),
                    tuple(str(key) for key in path),
                    parsed.text("decision"),
                    parsed.text("option"),
                )
            )
    absent = record.data.get("absent", [])
    if not isinstance(absent, list) or not all(isinstance(address, str) and address for address in absent):
        shape_error("absence assertions must name addresses", "inspection.absent")
    return Inspection(tuple(targets), tuple(str(address) for address in absent), tuple(bindings))


def unpack_batch(batch: Value) -> tuple[Value, Inspection]:
    if not isinstance(batch, dict):
        return batch, Inspection()
    if "members" not in batch or set(batch) - {"members", "inspection"}:
        shape_error("batch envelope requires members and optional inspection", "batch")
    return batch["members"], read_inspection(batch.get("inspection", {}))


def check_coverage(snapshot: Snapshot, members: list[Value], inspection: Inspection) -> tuple[Finding, ...]:
    """Every saving operation needs its own inspected target or absence assertion."""
    findings = []
    targets = {target.address for target in inspection.targets}
    absent = set(inspection.absent)
    for index, member in enumerate(members):
        if not isinstance(member, dict) or not isinstance(member.get("address"), str):
            continue
        address = member["address"]
        if not isinstance(address, str):
            continue
        create = "create" in member
        if address not in (absent if create else targets):
            variant = {True: Rule.ABSENCE_ASSERTION, False: Rule.INSPECTED_TARGET}[create]
            findings.append(
                Finding(
                    variant,
                    address,
                    "missing absence assertion; show it again" if create else "missing inspected target; show it again",
                    occurrence=("batch", index, "inspection"),
                    snapshot=snapshot.context,
                )
            )
    return tuple(findings)


def check_inspection(snapshot: Snapshot, inspection: Inspection) -> tuple[Finding, ...]:
    """Identify every stale target, absence and displayed field against the live baseline."""
    findings = []
    for index, target in enumerate(inspection.targets):
        entry = snapshot.subjects.get(target.address)
        if entry is None or not target.seen or fingerprint(entry.data) != target.seen:
            findings.append(
                Finding(
                    Rule.INSPECTED_TARGET,
                    target.address,
                    "inspected target changed or is missing; show it again",
                    occurrence=("inspection", "targets", index),
                    snapshot=snapshot.context,
                )
            )
    for index, address in enumerate(inspection.absent):
        identity = collision_key(address.partition("/")[2])
        collisions = tuple(owner for owner, entry in snapshot.entries.items() if collision_key(entry.text("id")) == identity)
        reserved = any(collision_key(name) == identity for name in snapshot.reserved_ids)
        if collisions or reserved:
            findings.append(
                Finding(
                    Rule.ABSENCE_ASSERTION,
                    address,
                    "asserted absence now collides; show it again",
                    addresses=collisions,
                    occurrence=("inspection", "absent", index),
                    snapshot=snapshot.context,
                )
            )
    for index, binding in enumerate(inspection.bindings):
        value = binding_value(snapshot, binding.address, binding.path, binding.decision, binding.option)
        if is_missing(value) or not binding.seen or fingerprint(value) != binding.seen:
            findings.append(
                Finding(
                    Rule.DISPLAYED_BINDING,
                    binding.address,
                    "displayed binding is missing or stale; show it again",
                    addresses=(binding.decision,) if binding.decision else (),
                    field_path=".".join(binding.path),
                    occurrence=("inspection", "bindings", index, *binding.path),
                    snapshot=snapshot.context,
                )
            )
    return tuple(findings)
