"""Pure all-or-nothing batch validation, without a storage or approval writer."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, replace

from ogy.check.checks import check, check_base, refuse_forks
from ogy.check.lean_language import filler_hints
from ogy.effective.assignments import duplicate_answer_ids
from ogy.effective.candidates import creations
from ogy.effective.links import Finding
from ogy.entries.batch import BatchMember
from ogy.entries.field_fills import bind_supplied, validate_fills
from ogy.entries.identities import validate_identity
from ogy.entries.model import (
    KINDS,
    Record,
    ShapeError,
    parse_fields,
    record_data,
    shape_error,
    text_matches,
    validate_entry,
    validate_patch,
)
from ogy.entries.rules import Rule
from ogy.entries.values import Value, same_literal
from ogy.events.reservations import removed_identities
from ogy.review.inspections import check_coverage, check_inspection, unpack_batch
from ogy.review.transitions import transition_projection
from ogy.storage.history_write import resolve_history
from ogy.storage.part_ids import normalize_allocations, reuses_retired
from ogy.write.allocation import MemberError, allocate_batch
from ogy.write.mutations import lost_keys, operation_patch, require_placement_only, reserve_losses
from ogy.write.protection import check_removed, protect_batch, validate_import_application
from ogy.write.put_refusals import refuse_slips
from ogy.write.renames import rename_requests, renamed_snapshot
from ogy.write.set_withdrawals import require_withdrawable, set_by_requests, withdrawn_snapshot
lazy from ogy.events.history import History
lazy from ogy.review.inspection_records import Inspection
lazy from ogy.storage.snapshot import Snapshot


@dataclass(frozen=True)
class BatchPreview:
    snapshot: Snapshot | None
    findings: tuple[Finding, ...]
    preview_only: bool = True
    members: tuple[BatchMember, ...] = ()
    allocated: bool = False
    moved: bool = False  # the batch renamed ids: the candidate already carries its move events

    @property
    def can_save(self) -> bool:
        """Concrete members may be saved; anonymous original input still requires those allocated ids."""
        return self.snapshot is not None and not self.preview_only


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
    bound = bind_supplied([patch], kind, supplied, defer_validation=True)[0]
    return BatchMember(address, operation, bound.data, bound.supplied, reason)


def apply_member(snapshot: Snapshot, member: BatchMember, seen: set[str]) -> None:
    address, operation, patch = member.address, member.operation, member.patch
    kind, _, identity = address.partition("/")
    validate_fills(member.patch, member.supplied)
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


def import_authority(
    snapshot: Snapshot, candidate: Snapshot, history: History | None, inspection: Inspection, *, saving: bool
) -> tuple[Snapshot, tuple[Finding, ...]]:
    """Prepare the single history, transition and inspection verdict used by preview and save."""
    imported = history is not None
    history = snapshot.history if history is None else history
    incoming: dict[str, Value] = {
        key: record_data(event) for key, event in history.events.items() if imported and key not in snapshot.history.events
    }
    created = creations(history)
    if saving and imported:
        history = resolve_history(snapshot, candidate, history)
    authority = replace(snapshot, history=history.reviewed(snapshot.entries).reviewed(candidate.entries))
    for target, (event, _) in created.items():
        if target not in snapshot.entries and target in candidate.entries:
            ref = authority.history.events[event].child("after").text(target)
            recorded = Record(authority.history.resolve(target, ref, candidate.entries))
            if not same_literal(candidate.entries[target].value("area"), recorded.value("area")):
                shape_error(f"initial placement contradicts creating answer: {target}", "area")
    validate_import_application(snapshot, candidate, authority, incoming)
    if saving and imported:
        # Policy losses are reserved by projection; other imported retirements constrain this batch now.
        projected = transition_projection(snapshot, authority)
        deferred = {key for address in authority.entries for key in lost_keys(authority, projected, address)}
        reserved, parts = removed_identities(authority.history, candidate.entries)
        authority = replace(
            authority,
            reserved_ids=snapshot.reserved_ids | (reserved - {identity for scope, identity in deferred if scope == "entries"}),
            reserved_parts=snapshot.reserved_parts | (parts - deferred),
        )
        for entry in snapshot.entries.values():
            validate_identity(entry.text("id"), (), authority.reserved_ids)
    stale = check_inspection(authority, inspection) if saving and imported else ()
    return authority, stale


def member_finding(snapshot: Snapshot, error: ValueError | TypeError, subject: str, occurrence: tuple[str | int, ...]) -> Finding:
    path = error.field_path if isinstance(error, ShapeError) else ""
    if isinstance(error, MemberError):
        subject, occurrence = error.address, ("batch", error.index)
    return Finding(Rule.BATCH_SHAPE, subject, str(error), field_path=path, occurrence=(*occurrence, path), snapshot=snapshot.context)


def member_list(batch: Value) -> list[Value]:
    if not isinstance(batch, list):
        shape_error("expected a list of batch members", "batch")
    return batch


def preview_renames(
    snapshot: Snapshot,
    members: list[Value],
    inspection: Inspection,
    renames: dict[str, str],
    *,
    saving: bool,
    preview_only: bool,
    base_findings: tuple[Finding, ...],
) -> BatchPreview:
    """A batch of id moves: inspected like any batch, then one renamed base checked as a candidate (and as storage when saving)."""
    stale = (*check_inspection(snapshot, inspection), *(check_coverage(snapshot, members, inspection) if saving else ()))
    if stale or base_findings:
        return BatchPreview(None, (*stale, *base_findings))
    candidate = renamed_snapshot(snapshot, renames)
    checked = check(candidate, mode="candidate", inherited=snapshot)
    if saving:
        checked.extend(finding for finding in check(candidate, mode="storage") if finding.check == "R1")
    findings = tuple(sorted(set(checked)))
    if any(finding.check == "R1" for finding in findings):
        return BatchPreview(None, findings)
    return BatchPreview(candidate, findings, preview_only, moved=True)


def preview_set_by(
    snapshot: Snapshot,
    members: list[Value],
    inspection: Inspection,
    rules: dict[str, tuple[str, str]],
    *,
    saving: bool,
    preview_only: bool,
    base_findings: tuple[Finding, ...],
) -> BatchPreview:
    """A batch of withdrawals that name their question: inspected like any batch, then one base checked as a candidate."""
    stale = (*check_inspection(snapshot, inspection), *(check_coverage(snapshot, members, inspection) if saving else ()))
    if stale or base_findings:
        return BatchPreview(None, (*stale, *base_findings))
    require_withdrawable(
        snapshot, rules, {target.address for target in inspection.targets} if saving else {question for question, _ in rules.values()}
    )
    candidate = withdrawn_snapshot(snapshot, rules)
    checked = check(candidate, mode="candidate", inherited=snapshot)
    if saving:
        checked.extend(finding for finding in check(candidate, mode="storage") if finding.check == "R1")
    findings = tuple(sorted(set(checked)))
    if any(finding.check == "R1" for finding in findings):
        return BatchPreview(None, findings)
    return BatchPreview(candidate, findings, preview_only, moved=True)


def standalone_preview(
    snapshot: Snapshot, batch: list[Value], inspection: Inspection, *, saving: bool, preview_only: bool, base_findings: tuple[Finding, ...]
) -> BatchPreview | None:
    """The batches that stand alone: id moves, and withdrawals that name their question; None for any other batch."""
    if (renames := rename_requests(batch)) is not None:
        return preview_renames(snapshot, batch, inspection, renames, saving=saving, preview_only=preview_only, base_findings=base_findings)
    if (rules := set_by_requests(batch)) is not None:
        return preview_set_by(snapshot, batch, inspection, rules, saving=saving, preview_only=preview_only, base_findings=base_findings)
    return None


def preview_batch(
    snapshot: Snapshot,
    batch: Value,
    *,
    preview_only: bool | None = None,
    creation_history: History | None = None,
    replay_base: Snapshot | None = None,
) -> BatchPreview:
    """Return a detached complete candidate or R1/R2/R3 repairs; never mutate either input."""
    if snapshot.forks or snapshot.errors or duplicate_answer_ids(snapshot.answers or ()) or reuses_retired(snapshot):
        return BatchPreview(None, refuse_forks(snapshot) or tuple(check(snapshot)))
    subject = "batch"
    removed: tuple[Finding, ...] = ()
    base_findings: tuple[Finding, ...] = ()
    occurrence: tuple[str | int, ...] = ("batch",)
    try:
        saving = preview_only is False or (preview_only is None and isinstance(batch, dict))
        base_findings = check_base(snapshot) if saving else ()
        preview_only = not saving or not isinstance(batch, dict)
        batch, inspection = unpack_batch(batch)
        batch = member_list(batch)
        if alone := standalone_preview(snapshot, batch, inspection, saving=saving, preview_only=preview_only, base_findings=base_findings):
            return alone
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
        stale = () if saving and creation_history is not None else check_inspection(snapshot, inspection)
        stale += check_coverage(snapshot, batch, inspection) if saving else ()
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
        authority, stale = import_authority(snapshot, candidate, creation_history, inspection, saving=saving)
        if stale:
            return BatchPreview(None, (*stale, *removed, *base_findings))
        candidate = replace(
            candidate, history=authority.history, reserved_ids=authority.reserved_ids, reserved_parts=authority.reserved_parts
        )
        candidate, protected_findings = protect_batch(authority, candidate, members, replay_base=snapshot, inspected_base=replay_base)
        if any(member.operation == "move" for member in members):
            require_placement_only(authored, candidate, members)
        protected_findings = (*base_findings, *protected_findings, *refuse_slips(snapshot, candidate, tuple(members)))
        candidate = normalize_allocations(reserve_losses(snapshot, candidate))
        candidate.hypothetical = snapshot.hypothetical
        checked = [*protected_findings, *check(candidate, mode="candidate", inherited=snapshot, creation_history=authority.history)]
        if saving:
            stored = check(candidate, mode="storage", creation_history=authority.history)
            checked.extend(finding for finding in stored if finding.check == "R1")
            candidate = replace(candidate, history=authority.history)
        findings = tuple(sorted({*checked, *filler_hints(snapshot, candidate, tuple(members))}))
        repairs = tuple(finding for finding in findings if finding.check == "R1")
        return (
            BatchPreview(None, findings)
            if repairs or protected_findings
            else BatchPreview(candidate, findings, preview_only, tuple(members), allocated)
        )
    except (ValueError, TypeError) as error:
        finding = member_finding(snapshot, error, subject, occurrence)
        return BatchPreview(None, (finding, *removed, *base_findings))
