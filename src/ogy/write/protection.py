"""R3 refuses replacement of approved meaning through ordinary batch writes."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from ogy.check.approvals import current_content, matches
from ogy.effective.assignments import effective_snapshot, pending_answers, placed, prescriptions, surviving_answers
from ogy.effective.candidates import option_snapshot
from ogy.effective.links import Finding
from ogy.entries.fingerprints import entry_image
from ogy.entries.identities import collision_key
from ogy.entries.records import thaw_value
from ogy.entries.rules import Rule
from ogy.entries.values import same_literal
from ogy.events.history_chain import chain_parents
from ogy.events.history_events import references, require
from ogy.review.base_projection import require_incoming_bases
from ogy.review.inspections import fingerprint
from ogy.review.review_dependencies import retained_targets
from ogy.review.transitions import incoming_transitions
lazy from ogy.entries.model import Record

if TYPE_CHECKING:
    from ogy.entries.batch import BatchMember
    from ogy.entries.values import Value
    from ogy.storage.snapshot import Snapshot


def fault(snapshot: Snapshot, variant: Rule, subject: str, text: str, *, decision: str = "", path: str = "") -> Finding:
    if not decision:
        decision = next((item.decision for item in prescriptions(snapshot) if item.target == subject), "")
    return Finding(variant, subject, text, addresses=(decision,) if decision else (), field_path=path, snapshot=snapshot.context)


def check_history(
    snapshot: Snapshot,
    candidate: Snapshot,
    *,
    replaying: bool = False,
    displaced: frozenset[tuple[str, str, tuple[str, ...]]] = frozenset(),
) -> list[Finding]:
    findings = []
    created = {target for _, _, target in placed(snapshot)} if replaying else set()
    for item in prescriptions(snapshot):
        if (item.answer, item.target, item.path) in displaced:
            continue
        before = current_content(snapshot, item.target, item.path)
        after = current_content(candidate, item.target, item.path)
        event = snapshot.history.events.get(item.answer)
        initial = (
            event is not None
            and not before[0]
            and item.target not in created
            and event.child("before").value(item.target) is not None
            and same_literal(event.child("before").value(item.target), entry_image(snapshot.entries, item.target))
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
                    else replacement_text(item.decision, item.target, candidate),
                    decision=item.decision,
                    path=".".join(item.path),
                )
            )
    return findings


def replacement_text(decision: str, target: str, candidate: Snapshot) -> str:
    """A withdrawn target an answer prescribes is refused as replacing approved meaning; say how its question is named."""
    text = "direct replacement of approved meaning"
    return text if target in candidate.entries else f"{text}; withdraw {target} with set_by: {decision} to keep that answer in force"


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
    require_incoming_bases(retained, snapshot.history)
    authored_entries = candidate.entries
    candidate, displaced = switch_projection(retained, snapshot, candidate)
    projected = replace(candidate, history=snapshot.history.reviewed(snapshot.entries))
    # Reapplying policy would erase inherited hypothetical fills; saves reject those bases upstream.
    if not snapshot.hypothetical:
        projected = effective_snapshot(projected)
    for event, transition in incoming_transitions(retained, snapshot.history):
        for target in transition.targets:
            actual = entry_image(projected.entries, target)
            require(
                same_literal(actual, event.child("after").value(target)),
                f"switch effective result differs from reviewed after-image: {target}",
            )
    findings.extend(check_history(replace(snapshot, entries=candidate.entries), projected))
    retained = replace(retained, entries=authored_entries, history=retained.history.reviewed(retained.entries))
    findings.extend(check_history(retained, projected, replaying=True, displaced=displaced))
    for item in prescriptions(projected):
        fingerprint(item.value)
    return projected, tuple(findings)


def switch_projection(
    retained: Snapshot,
    authority: Snapshot,
    candidate: Snapshot,
) -> tuple[Snapshot, frozenset[tuple[str, str, tuple[str, ...]]]]:
    """Validate named transitions once, then restore their detached replay baselines."""
    displaced = set()
    for event, transition in incoming_transitions(retained, authority.history):
        decision = event.child("choice").text("decision")
        require(
            named_displacement(
                transition.supersedes, event.records("supersedes"), pending=frozenset(a.id for a in pending_answers(retained))
            ),
            "switch displacement must name the effective predecessor and fields",
        )
        require(
            transition.targets <= retained_targets(event, decision) | {decision},
            "switch targets are outside the reviewed card",
        )
        for side, source in (("before", retained), ("after", transition.snapshot)):
            expected: dict[str, Value] = {target: entry_image(source.entries, target) for target in transition.targets}
            require(same_literal(event.value(side), expected), f"switch recorded {side} differs from the reviewed transition")
        for target in transition.targets:
            require(candidate.entries.get(target) == retained.entries.get(target), "authored patch cannot accompany switch displacement")
        candidate = transition.apply(candidate)
        for item in prescriptions(retained):
            if item.answer == transition.predecessor and matches(current_content(retained, item.target, item.path), item.value):
                displaced.add((item.answer, item.target, item.path))
    return candidate, frozenset(displaced)


def named_displacement(expected: tuple[dict[str, Value], ...], supplied: list[Record], *, pending: frozenset[str] = frozenset()) -> bool:
    """Require the whole edge set, retaining effective coverage and exact pending clarification."""
    if len(expected) != len(supplied):
        return False
    for wanted in expected:
        matches = [edge for edge in supplied if edge.value("event") == wanted["event"] and edge.value("target") == wanted["target"]]
        if len(matches) != 1:
            return False
        fields = wanted["fields"]
        paths = matches[0].value("fields")
        if not isinstance(fields, list) or not isinstance(paths, list):
            return False
        # Root retirement has the same meaning as the empty field list in the event codec.
        required = fields or [[]]
        named = paths or [[]]
        if matches[0].text("event") in pending:
            covered = same_literal(sorted(required, key=fingerprint), sorted(named, key=fingerprint))
        else:
            covered = all(any(isinstance(p, list) and isinstance(q, list) and q[: len(p)] == p for p in named) for q in required)
        if not covered:
            return False
    return True


def validate_import_application(current: Snapshot, literal: Snapshot, authority: Snapshot, events: dict[str, Value]) -> None:
    """An imported prescription cannot discard actual content absent from its transition."""
    for key, event in authority.history.events.items():
        if key not in events or key in current.history.events or event.text("condition") == "pending":
            continue
        roots = {target for target in event.child("base").data if not chain_parents(authority.history.events, event, target)}
        for target in roots:
            actual = entry_image(current.entries, target)
            before = references(event.value("before"))[target]
            require(
                before == actual, f"imported {event.text('operation')} would replace live content outside its recorded transition: {target}"
            )
    for answer, (owner, option) in surviving_answers(authority):
        if answer.id not in events:
            continue
        projected = option_snapshot(literal, option, owner, answer=answer.id, creation_history=authority.history)
        effects = thaw_value(option.sets())
        for target in effects if isinstance(effects, dict) else ():
            if literal.entries.get(target) == projected.entries.get(target):
                continue
            actual = entry_image(current.entries, target)
            before = references(authority.history.events[answer.id].value("before"))[target]
            require(before == actual, f"imported answer would replace live content outside its recorded transition: {target}")
