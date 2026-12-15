"""R3 refuses replacement of approved meaning through ordinary batch writes."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from ogy.v3.approvals import current_content, matches
from ogy.v3.assignments import effective_snapshot, placed, prescriptions
from ogy.v3.identities import collision_key
from ogy.v3.inspections import fingerprint
from ogy.v3.links import Finding
from ogy.v3.rules import Rule
from ogy.v3.values import same_literal

if TYPE_CHECKING:
    from ogy.v3.allocation import BatchMember
    from ogy.v3.snapshot import Snapshot
    from ogy.v3.values import Value


def fault(snapshot: Snapshot, variant: Rule, subject: str, text: str, *, decision: str = "", path: str = "") -> Finding:
    if not decision:
        decision = next((item.decision for item in prescriptions(snapshot) if item.target == subject), "")
    return Finding(variant, subject, text, addresses=(decision,) if decision else (), field_path=path, snapshot=snapshot.context)


def check_history(snapshot: Snapshot, candidate: Snapshot, *, replaying: bool = False) -> list[Finding]:
    findings = []
    created = placed(snapshot) if replaying else frozenset()
    for item in prescriptions(snapshot):
        before = current_content(snapshot, item.target, item.path)
        after = current_content(candidate, item.target, item.path)
        restores_creation = (item.answer, item.decision, item.target) in created and (
            not isinstance(item.value, dict) or not matches(before, item.value)
        )
        if not same_literal([before[0], before[1]], [after[0], after[1]]) and (restores_creation or not matches(after, item.value)):
            findings.append(
                fault(
                    snapshot,
                    Rule.PROTECTED_MEANING,
                    item.target,
                    "direct replacement of approved meaning",
                    decision=item.decision,
                    path=".".join(item.path),
                )
            )
    return findings


def check_removed(snapshot: Snapshot, members: list[Value]) -> tuple[Finding, ...]:
    findings = []
    reserved = {collision_key(identity) for identity in snapshot.reserved_ids}
    for member in members:
        if isinstance(member, dict) and "create" in member:
            address = member.get("address")
            if isinstance(address, str) and collision_key(address.partition("/")[2]) in reserved:
                findings.append(fault(snapshot, Rule.PROTECTION_RECORD, address, "removed identities cannot be reused", path="id"))
    return tuple(findings)


def check_placement(snapshot: Snapshot, candidate: Snapshot, members: list[BatchMember]) -> list[Finding]:
    return [
        fault(snapshot, Rule.PROTECTED_MEANING, member.address, "only move may change area placement", path="area")
        for member in members
        if member.operation != "move"
        and (before := snapshot.entries.get(member.address)) is not None
        and (after := candidate.entries.get(member.address)) is not None
        and not same_literal(before.value("area"), after.value("area"))
    ]


def protect_batch(snapshot: Snapshot, candidate: Snapshot, members: list[BatchMember]) -> tuple[Snapshot, tuple[Finding, ...]]:
    """Keep reviewed meaning while ordinary batches edit candidate text."""
    findings = check_history(snapshot, candidate) + check_placement(snapshot, candidate, members)
    if findings:
        return candidate, tuple(findings)
    projected = replace(candidate, history=snapshot.history.reviewed(snapshot.entries))
    # Reapplying policy would erase inherited hypothetical fills; saves reject those bases upstream.
    if not snapshot.hypothetical:
        projected = effective_snapshot(projected)
    findings.extend(check_history(candidate, projected, replaying=True))
    for item in prescriptions(projected):
        fingerprint(item.value)
    return projected, tuple(findings)
