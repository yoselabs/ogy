"""Compare explicitly claimed fields with the surviving effective prescriptions."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.assignments import prescribed_fields, prescriptions
from ogy.v3.links import Finding
from ogy.v3.model import Unresolved, same_literal
from ogy.v3.rules import Rule

if TYPE_CHECKING:
    from ogy.v3.model import Value
    from ogy.v3.snapshot import Snapshot


def current_content(snapshot: Snapshot, target: str, path: tuple[str, ...]) -> tuple[bool, Value]:
    entry = snapshot.entries.get(target)
    if entry is None:
        return False, None
    value: Value = entry.data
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


def known_meaning(value: Value) -> bool:
    if isinstance(value, list):
        return all(known_meaning(item) for item in value)
    if isinstance(value, dict):
        return all(known_meaning(item) for item in value.values())
    return not isinstance(value, Unresolved)


def check_approvals(snapshot: Snapshot) -> list[Finding]:
    effective = prescriptions(snapshot)
    findings = []
    for claim in snapshot.approval_claims:
        target = [item for item in effective if item.target == claim.target]
        paths = {path for field in claim.fields for path, _ in prescribed_fields(current_content(snapshot, claim.target, field)[1], field)}
        paths.update(item.path for item in target if any(item.path[: len(field)] == field for field in claim.fields))
        for path in sorted(paths):
            approved = [item for item in target if item.path == path]
            known = approved if approved and all(known_meaning(item.value) for item in approved) else []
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
                )
            )
    return findings
