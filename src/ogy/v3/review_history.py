"""Read-only review selection and disclosure of immutable recorded choices."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from ogy.v3.approvals import current_content, matches
from ogy.v3.assignments import effective_answers, effective_snapshot, pending_answers, prescriptions
from ogy.v3.candidates import decision_body
from ogy.v3.field_fills import bind_options
from ogy.v3.fingerprints import fingerprint
from ogy.v3.inspections import binding_value
from ogy.v3.model import Record, ShapeError, Value, record_data, same_literal
from ogy.v3.readiness import exact
from ogy.v3.records import thaw_value
from ogy.v3.review_dependencies import question_targets, retained_targets
from ogy.v3.values import is_missing
from ogy.v3.work import decision_work

if TYPE_CHECKING:
    from collections.abc import Callable

    from ogy.v3.model import EffectiveAnswer
    from ogy.v3.snapshot import Snapshot


def review_changes(snapshot: Snapshot, address: str) -> tuple[str, ...]:
    """Explain reopened meaning using current work, reviewed choices and receipt baselines."""
    answers = effective_answers(snapshot)
    reasons = {item.subject.partition("#")[2] for item in decision_work(snapshot, answers) if item.subject.partition("#")[0] == address}
    active = effective_snapshot(snapshot)
    for answer in answers:
        if answer.decision == address:
            reasons.update(answer_changes(snapshot, active, answer))
    for item in prescriptions(snapshot):
        if item.decision == address and not matches(current_content(snapshot, item.target, item.path), item.value):
            present, candidate_value = current_content(snapshot, item.target, item.path)
            location = item.target + ("." + ".".join(item.path) if item.path else "")
            reasons.add(f"{location}: recorded {exact(item.value)}; candidate {exact(candidate_value) if present else 'absent'}")
    return tuple(sorted(reasons))


def answer_changes(snapshot: Snapshot, active: Snapshot, answer: EffectiveAnswer) -> set[str]:
    address = answer.decision
    entry = snapshot.entries[address]
    event = snapshot.history.events.get(answer.id)
    reviewed = snapshot.history.reviewed_option(event, snapshot.entries) if event else answer.option
    supplied_value = event.child("choice").value("fills") if event else {}
    supplied = supplied_value if isinstance(supplied_value, dict) else {}
    try:
        options = bind_options(entry, supplied)
    except ShapeError:
        options = entry.options()
    current = next((option for option in options if option.text("id") == reviewed.text("id")), None)
    reasons = set()
    if current != reviewed:
        reasons.add(f"option {reviewed.text('id')} differs from recorded choice {answer.id}")
    if event is None:
        return reasons
    before = Record(snapshot.history.resolve(address, event.child("before").text(address), snapshot.entries))
    old = {key: value for key, value in record_data(decision_body(before)).items() if key != "proposal"}
    new = {key: value for key, value in record_data(decision_body(entry)).items() if key != "proposal"}
    old_options: list[Value] = [record_data(option) for option in bind_options(before, supplied)]
    new_options: list[Value] = [record_data(option) for option in options]
    if not same_literal(old, new) or not same_literal(old_options, new_options):
        reasons.add(f"question meaning differs from {answer.id}")
    return reasons | dependency_changes(snapshot, active, answer)


def reviewed_inputs(snapshot: Snapshot) -> Callable[[EffectiveAnswer], bool]:
    """Supply live authority with the same dependency comparison used by reopened reviews."""
    active = effective_snapshot(snapshot)
    return lambda answer: not dependency_changes(snapshot, active, answer)


def dependency_changes(snapshot: Snapshot, active: Snapshot, answer: EffectiveAnswer) -> set[str]:
    """Compare reviewed membership and baselines, accounting for the answer's own writes."""
    address = answer.decision
    entry = snapshot.entries[address]
    event = snapshot.history.events.get(answer.id)
    if event is None:
        return set()
    reviewed = snapshot.history.reviewed_option(event, snapshot.entries)
    reasons: set[str] = set()
    previous = retained_targets(event, address)
    current_targets = question_targets(active, entry)
    if current_targets != previous:
        old_members: list[Value] = [*sorted(previous)]
        new_members: list[Value] = [*sorted(current_targets)]
        reasons.add(f"dependency membership changed since {answer.id}: {exact(old_members)} -> {exact(new_members)}")
    sets = thaw_value(reviewed.sets())
    written = set(sets) if isinstance(sets, dict) else set()
    for target in sorted(previous):
        if target == address:
            continue
        expected_ref = event.child("receipt").child("targets").value(target)
        root = target.partition("#")[0]
        if root in written:
            after = event.child("after").text(root)
            entries = dict(active.entries)
            if after:
                entries[root] = Record(snapshot.history.resolve(root, after, snapshot.entries))
            else:
                entries.pop(root, None)
            reviewed_value = binding_value(replace(active, entries=entries), target)
            expected_ref = None if is_missing(reviewed_value) else fingerprint(reviewed_value)
        value = binding_value(active, target)
        current_ref = None if is_missing(value) else fingerprint(value)
        if current_ref != expected_ref:
            reasons.add(f"{target} changed since {answer.id}")
    return reasons


def review_selection(snapshot: Snapshot) -> tuple[str, ...]:
    return tuple(
        address
        for address, entry in sorted(snapshot.entries.items())
        if entry.text("kind") == "decision" and review_changes(snapshot, address)
    )


def related_decisions(snapshot: Snapshot, address: str) -> tuple[str, ...]:
    """Find review cards for this entry, including dependencies retained in past receipts."""
    related = {address} if snapshot.entries[address].text("kind") == "decision" else set()
    active = effective_snapshot(snapshot)
    for identity, entry in snapshot.entries.items():
        if entry.text("kind") != "decision":
            continue
        targets = question_targets(active, entry)
        if any(target.partition("#")[0] == address for target in targets):
            related.add(identity)
    for event in snapshot.history.events.values():
        if event.text("operation") != "answer":
            continue
        decision = event.child("choice").text("decision")
        targets = retained_targets(event, decision)
        if any(target.partition("#")[0] == address for target in targets):
            related.add(decision)
    return tuple(sorted(identity for identity in related if identity in snapshot.entries))


def recorded_choices(snapshot: Snapshot, decisions: tuple[str, ...]) -> list[Value]:
    effective = {answer.id for answer in effective_answers(snapshot)}
    pending = {answer.id for answer in pending_answers(snapshot)}
    choices: list[Value] = []
    for identity, event in sorted(snapshot.history.events.items()):
        if event.text("operation") != "answer" or event.child("choice").text("decision") not in decisions:
            continue
        receipt = event.child("receipt")
        choices.append(
            {
                **{key: value for key, value in event.data.items() if key not in {"before", "after", "receipt"}},
                "id": identity,
                "status": "effective" if identity in effective else "pending" if identity in pending else "superseded",
                "option": record_data(snapshot.history.reviewed_option(event, snapshot.entries)),
                "receipt": {"meaning": receipt.value("meaning"), "cards": receipt.value("cards")},
            }
        )
    return choices
