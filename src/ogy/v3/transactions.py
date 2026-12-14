"""Pure all-or-nothing batch validation, without a storage or approval writer."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, replace

from ogy.v3.allocation import BatchMember, FieldFill, MemberError, allocate_batch
from ogy.v3.assignments import duplicate_answer_ids
from ogy.v3.checks import check, check_base
from ogy.v3.identities import validate_identity
from ogy.v3.inspections import check_coverage, check_inspection, unpack_batch
from ogy.v3.links import Finding
from ogy.v3.model import (
    KINDS,
    Record,
    ShapeError,
    literal_data,
    parse_fields,
    record_data,
    shape_error,
    text_matches,
    validate_entry,
    validate_field,
    validate_patch,
)
from ogy.v3.mutations import operation_patch, require_placement_only, reserve_losses
from ogy.v3.part_ids import normalize_allocations, reuses_retired
from ogy.v3.protection import check_removed, protect_batch
from ogy.v3.rules import Rule
from ogy.v3.schema import COMMON, SHAPES
from ogy.v3.values import Value, binding_marker, same_literal
lazy from ogy.v3.snapshot import Snapshot


@dataclass(frozen=True)
class BatchPreview:
    snapshot: Snapshot | None
    findings: tuple[Finding, ...]
    preview_only: bool = True
    members: tuple[BatchMember, ...] = ()
    allocated: bool = False

    @property
    def can_save(self) -> bool:
        """Concrete members may be saved; anonymous original input still requires those allocated ids."""
        return self.snapshot is not None and not self.preview_only


def bind_fills(
    data: dict[str, Value],
    shape: str,
    supplied: dict[str, Value],
    used: set[str],
    filled: list[FieldFill],
    *,
    path: str = "entry",
    keys: tuple[str | int, ...] = (),
) -> dict[str, Value]:
    """Bind authored markers once; supplied replacements are complete field values, not new templates."""
    if shape not in SHAPES:
        shape_error(f"{path}: invalid patch target", path)
    fields = {**COMMON, **SHAPES[shape]} if shape in KINDS else SHAPES[shape]
    bound = deepcopy(data)
    for key, original in data.items():
        value = original
        if key not in fields:
            shape_error(f"{path}.{key}: unknown field", f"{path}.{key}")
        form = fields[key]
        location = f"{path}.{key}"
        marker = binding_marker(value)
        if key in {"id", "kind", "area"} and marker is not None:
            validate_field(value, form, location, identity=True)
        if marker is not None:
            bound[key] = literal_data(marker)
            if marker.name in supplied:
                used.add(marker.name)
                bound[key] = deepcopy(supplied[marker.name])
                filled.append(FieldFill((*keys, key), shape, key, location))
            continue
        if isinstance(value, dict) and form in SHAPES:
            bound[key] = bind_fills(value, form, supplied, used, filled, path=location, keys=(*keys, key))
        elif isinstance(value, list) and form.startswith("list:"):
            bound[key] = [
                bind_fills(item, form[5:], supplied, used, filled, path=f"{location}[{index}]", keys=(*keys, key, index))
                if isinstance(item, dict)
                else item
                for index, item in enumerate(value)
            ]
        elif isinstance(value, dict) and (form.startswith("map:") or form == "patches") and marker is None:
            bound[key] = {
                name: bind_fills(
                    item,
                    name.split("/")[0] if form == "patches" else form[4:],
                    supplied,
                    used,
                    filled,
                    path=f"{location}/{name}",
                    keys=(*keys, key, name),
                )
                if isinstance(item, dict)
                else item
                for name, item in value.items()
            }
    return bound


def batch_member(value: Value) -> BatchMember:
    operations = {"create", "patch", "move", "withdraw", "convert"}
    if not isinstance(value, dict) or set(value) - {"address", "fills", "reason", *operations}:
        shape_error("batch member requires address and one create, patch, move, withdraw or convert mapping")
    address = value.get("address")
    if not isinstance(address, str):
        shape_error("batch address must be kind/id", "address")
    kind, slash, identity = address.partition("/")
    if kind not in KINDS or (slash and not text_matches(identity, "id")):
        shape_error(f"invalid batch address {address}", "address")
    operations &= set(value)
    if len(operations) != 1:
        shape_error("batch member requires exactly one operation", "address")
    operation = operations.pop()
    patch, reason = operation_patch(operation, value)
    if not slash and operation != "create":
        shape_error("patch address must be kind/id", "address")
    supplied = value.get("fills", {})
    if not isinstance(supplied, dict):
        shape_error("fills must be a mapping", "fills")
    used: set[str] = set()
    filled: list[FieldFill] = []
    bound = bind_fills(patch, kind, supplied, used, filled)
    if set(supplied) != used:
        shape_error("fills contain unused names", "fills")
    return BatchMember(address, operation, bound, tuple(filled), reason)


def validate_supplied(member: BatchMember) -> None:
    for fill in member.supplied:
        value: Value = member.patch
        for key in fill.path:
            match (value, key):
                case (dict() as mapping, str() as name):
                    value = mapping[name]
                case (list() as items, int() as index):
                    value = items[index]
                case _:
                    shape_error("invalid supplied field location", fill.location)
        fields = {**COMMON, **SHAPES[fill.shape]} if fill.shape in KINDS else SHAPES[fill.shape]
        parsed = parse_fields({fill.field: value}, fill.shape, patch=True)[fill.field]
        validate_field(parsed, fields[fill.field], fill.location)


def apply_member(snapshot: Snapshot, member: BatchMember, seen: set[str]) -> None:
    address, operation, patch = member.address, member.operation, member.patch
    kind, _, identity = address.partition("/")
    validate_supplied(member)
    validate_patch(patch, kind)
    if address in seen:
        shape_error(f"duplicate batch address {address}", "address")
    seen.add(address)
    existing = snapshot.entries.get(address)
    if operation == "create":
        validate_identity(identity, (entry.text("id") for entry in snapshot.entries.values()), snapshot.reserved_ids)
    elif existing is None:
        shape_error(f"patch target does not exist: {address}", "address")
    if operation == "withdraw":
        del snapshot.entries[address]
        return
    for key, expected in (("id", identity), ("kind", kind)):
        if key in patch and not same_literal(patch[key], expected):
            shape_error(f"{key} cannot change entry identity", key)
    baseline = existing or Record({"kind": kind, "id": identity})
    parsed = Record(parse_fields(patch, kind, patch=True))
    snapshot.entries[address] = validate_entry(record_data(baseline.patched(parsed)), address)


def preview_batch(snapshot: Snapshot, batch: Value, *, preview_only: bool | None = None) -> BatchPreview:
    """Return a detached complete candidate or R1/R2/R3 repairs; never mutate either input."""
    if snapshot.errors or duplicate_answer_ids(snapshot.answers or ()) or reuses_retired(snapshot):
        return BatchPreview(None, tuple(check(snapshot)))
    subject = "batch"
    removed: tuple[Finding, ...] = ()
    base_findings: tuple[Finding, ...] = ()
    occurrence: tuple[str | int, ...] = ("batch",)
    try:
        saving = preview_only is False or (preview_only is None and isinstance(batch, dict))
        base_findings = check_base(snapshot) if saving else ()
        preview_only = not saving or not isinstance(batch, dict)
        batch, inspection = unpack_batch(batch)
        if not isinstance(batch, list):
            shape_error("expected a list of batch members", "batch")
        prepared = []
        for index, member in enumerate(batch):
            occurrence = ("batch", index)
            subject = member.get("address", "batch") if isinstance(member, dict) else "batch"
            subject = subject if isinstance(subject, str) else "batch"
            prepared.append(batch_member(member))
        members, allocated_ids = allocate_batch(snapshot, prepared)
        allocated = any(not same_literal(before.data(), after.data()) for before, after in zip(prepared, members, strict=True))
        batch = [member.data() for member in members]
        removed = check_removed(snapshot, batch)
        stale = check_inspection(snapshot, inspection) + (check_coverage(snapshot, batch, inspection) if saving else ())
        if stale:
            return BatchPreview(None, (*stale, *removed, *base_findings))
        candidate = replace(
            snapshot,
            entries=deepcopy(snapshot.entries),
            subjects={},
            errors=deepcopy(snapshot.errors),
            allocated_ids=allocated_ids,
        )
        seen: set[str] = set()
        for index, member in enumerate(members):
            occurrence = ("batch", index)
            subject = member.address
            apply_member(candidate, member, seen)
        candidate = replace(candidate)
        authored: dict[str, Value] = {address: record_data(entry) for address, entry in candidate.entries.items()}
        candidate, protected_findings = protect_batch(snapshot, candidate)
        if any(member.operation == "move" for member in members):
            require_placement_only(authored, candidate, members)
        protected_findings = (*base_findings, *protected_findings)
        candidate = normalize_allocations(reserve_losses(snapshot, candidate))
        candidate.hypothetical = snapshot.hypothetical
        checked = [*protected_findings, *check(candidate, mode="candidate", inherited=snapshot)]
        if saving:
            checked.extend(finding for finding in check(candidate, mode="storage") if finding.check == "R1")
        findings = tuple(sorted(set(checked)))
        repairs = tuple(finding for finding in findings if finding.check == "R1")
        return (
            BatchPreview(None, findings)
            if repairs or protected_findings
            else BatchPreview(candidate, findings, preview_only, tuple(members), allocated)
        )
    except (ValueError, TypeError) as error:
        path = error.field_path if isinstance(error, ShapeError) else ""
        if isinstance(error, MemberError):
            subject, occurrence = error.address, ("batch", error.index)
        finding = Finding(
            Rule.BATCH_SHAPE,
            subject,
            str(error),
            field_path=path,
            occurrence=(*occurrence, path),
            snapshot=snapshot.context,
        )
        return BatchPreview(None, (finding, *removed, *base_findings))
