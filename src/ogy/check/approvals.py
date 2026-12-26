"""Compare explicitly claimed fields with the surviving effective prescriptions."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.effective.assignments import prescriptions, proposed_prescriptions
from ogy.effective.links import Finding
from ogy.entries.fields import prescribed_fields
from ogy.entries.model import record_data, same_literal
from ogy.entries.rules import Rule
from ogy.entries.values import is_known

if TYPE_CHECKING:
    from ogy.entries.model import Prescription, Value
    from ogy.storage.snapshot import Snapshot


def current_content(snapshot: Snapshot, target: str, path: tuple[str, ...]) -> tuple[bool, Value]:
    entry = snapshot.entries.get(target)
    if entry is None:
        return False, None
    value: Value = record_data(entry)
    for key in path:
        if not isinstance(value, dict) or key not in value:
            return False, None
        value = value[key]
    return True, value


def matches(content: tuple[bool, Value], approved: Value) -> bool:
    # Mapping prescriptions require presence; only their named descendants constrain content.
    present, current = content
    if approved is None:
        return not present
    return present and (isinstance(current, dict) if isinstance(approved, dict) else same_literal(current, approved))


def check_approvals(snapshot: Snapshot) -> list[Finding]:
    return claim_differences(snapshot, prescriptions(snapshot))


def check_proposed_claims(snapshot: Snapshot) -> list[Finding]:
    """Reject inconsistent projected claims; this comparison cannot supply approval."""
    return claim_differences(snapshot, proposed_prescriptions(snapshot))


def claim_differences(snapshot: Snapshot, constraints: list[Prescription]) -> list[Finding]:
    findings = []
    for claim in snapshot.approval_claims:
        target = [item for item in constraints if item.target == claim.target]
        paths = {path for field in claim.fields for path, _ in prescribed_fields(current_content(snapshot, claim.target, field)[1], field)}
        paths.update(item.path for item in target if any(item.path[: len(field)] == field for field in claim.fields))
        for path in sorted(paths):
            approved = [item for item in target if item.path == path]
            known = approved if approved and all(is_known(item.value) for item in approved) else []
            if known and all(matches(current_content(snapshot, claim.target, path), item.value) for item in known):
                continue
            variant = {False: Rule.MISSING_APPROVAL, True: Rule.MEANING_PRESERVATION}[bool(known)]
            findings.append(
                Finding(
                    variant,
                    claim.target,
                    "claimed meaning has no effective approval" if not known else "claimed meaning differs from the effective answer",
                    addresses=tuple(sorted({item.decision for item in approved})),
                    field_path=".".join(path),
                    occurrence=path,
                    obligation="approved-meaning",
                    snapshot=snapshot.context,
                )
            )
    return findings
