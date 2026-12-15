"""R3 refuses replacement of approved meaning through ordinary batch writes."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from ogy.v3.approvals import current_content, matches
from ogy.v3.assignments import effective_answers, effective_snapshot, placed, prescribed_options, prescriptions
from ogy.v3.candidates import option_snapshot
from ogy.v3.history_events import references, require
from ogy.v3.identities import collision_key
from ogy.v3.inspections import fingerprint
from ogy.v3.links import Finding
from ogy.v3.model import record_data
from ogy.v3.records import thaw_value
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
    created = {target for _, _, target in placed(snapshot)} if replaying else set()
    for item in prescriptions(snapshot):
        before = current_content(snapshot, item.target, item.path)
        after = current_content(candidate, item.target, item.path)
        event = snapshot.history.events.get(item.answer)
        live = snapshot.entries.get(item.target)
        initial = (
            event is not None
            and not before[0]
            and item.target not in created
            and event.child("before").value(item.target) is not None
            and same_literal(event.child("before").value(item.target), fingerprint(record_data(live)) if live is not None else None)
            and not any(
                key != item.answer
                and later.text("condition") != "pending"
                and item.target in later.child("before").data
                and later.child("before").value(item.target) == event.child("after").value(item.target)
                for key, later in snapshot.history.events.items()
            )
        )
        restores_live = (
            replaying and event is not None and not initial and (not isinstance(item.value, dict) or not matches(before, item.value))
        )
        if not same_literal([before[0], before[1]], [after[0], after[1]]) and (restores_live or not matches(after, item.value)):
            unchanged = event is not None and event.child("before").value(item.target) == event.child("after").value(item.target)
            findings.append(
                fault(
                    snapshot,
                    Rule.PROTECTED_MEANING,
                    item.target,
                    f"imported answer would replace live content outside its recorded transition: {item.target}"
                    if restores_live and unchanged
                    else "direct replacement of approved meaning",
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


def protect_batch(
    snapshot: Snapshot,
    candidate: Snapshot,
    members: list[BatchMember],
    *,
    replay_base: Snapshot | None = None,
    inspected_base: Snapshot | None = None,
) -> tuple[Snapshot, tuple[Finding, ...]]:
    """Keep reviewed meaning while ordinary batches edit candidate text."""
    retained = replay_base if replay_base is not None else snapshot
    inspected = replace(inspected_base, answers=None) if inspected_base is not None else retained
    findings = (
        check_history(inspected, retained)
        + check_history(retained, candidate)
        + check_history(snapshot, candidate)
        + check_placement(snapshot, candidate, members)
    )
    if findings:
        return candidate, tuple(findings)
    projected = replace(candidate, history=snapshot.history.reviewed(snapshot.entries))
    # Reapplying policy would erase inherited hypothetical fills; saves reject those bases upstream.
    if not snapshot.hypothetical:
        projected = effective_snapshot(projected)
    findings.extend(check_history(replace(snapshot, entries=candidate.entries), projected))
    retained = replace(retained, entries=candidate.entries, history=retained.history.reviewed(retained.entries))
    findings.extend(check_history(retained, projected, replaying=True))
    for item in prescriptions(projected):
        fingerprint(item.value)
    return projected, tuple(findings)


def validate_import_application(current: Snapshot, literal: Snapshot, authority: Snapshot, events: dict[str, Value]) -> None:
    """An imported prescription cannot discard actual content absent from its transition."""
    for answer, (owner, option) in zip(effective_answers(authority), prescribed_options(authority), strict=True):
        if answer.id not in events:
            continue
        projected = option_snapshot(literal, option, owner, answer=answer.id, creation_history=authority.history)
        effects = thaw_value(option.sets())
        for target in effects if isinstance(effects, dict) else ():
            if literal.entries.get(target) == projected.entries.get(target):
                continue
            live = current.entries.get(target)
            actual = fingerprint(record_data(live)) if live is not None else None
            before = references(authority.history.events[answer.id].value("before"))[target]
            require(before == actual, f"imported answer would replace live content outside its recorded transition: {target}")
