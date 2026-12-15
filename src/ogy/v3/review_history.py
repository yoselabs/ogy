"""Read-only review selection and disclosure of immutable recorded choices."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from ogy.v3.approvals import current_content, matches
from ogy.v3.assignments import effective_answers, effective_snapshot, pending_answers, prescriptions
from ogy.v3.fingerprints import fingerprint
from ogy.v3.inspections import binding_value
from ogy.v3.model import Record, Value, record_data, same_literal
from ogy.v3.readiness import exact
from ogy.v3.records import thaw_value
from ogy.v3.values import is_missing
from ogy.v3.work import decision_work

if TYPE_CHECKING:
    from ogy.v3.snapshot import Snapshot


def review_changes(snapshot: Snapshot, address: str) -> tuple[str, ...]:
    """Explain reopened meaning using current work, reviewed choices and receipt baselines."""
    answers = effective_answers(snapshot)
    selected = [answer for answer in answers if answer.decision == address]
    reasons = {item.subject.partition("#")[2] for item in decision_work(snapshot, answers) if item.subject.partition("#")[0] == address}
    entry = snapshot.entries[address]
    active = effective_snapshot(snapshot)
    for answer in selected:
        event = snapshot.history.events.get(answer.id)
        reviewed = snapshot.history.reviewed_option(event, snapshot.entries) if event else answer.option
        current_option = next((option for option in entry.options() if option.text("id") == reviewed.text("id")), None)
        if current_option != reviewed:
            reasons.add(f"option {reviewed.text('id')} differs from recorded choice {answer.id}")
        if event is None:
            continue
        ref = event.child("before").text(address)
        before = Record(snapshot.history.resolve(address, ref, snapshot.entries))
        old = {key: value for key, value in record_data(before).items() if key != "proposal"}
        new = {key: value for key, value in record_data(entry).items() if key != "proposal"}
        if not same_literal(old, new):
            reasons.add(f"question meaning differs from {answer.id}")
        sets = thaw_value(reviewed.sets())
        written = set(sets) if isinstance(sets, dict) else set()
        for target, baseline in event.child("receipt").child("targets").data.items():
            expected_ref = baseline
            if target == address:
                continue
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
    for item in prescriptions(snapshot):
        if item.decision == address and not matches(current_content(snapshot, item.target, item.path), item.value):
            present, candidate_value = current_content(snapshot, item.target, item.path)
            location = item.target + ("." + ".".join(item.path) if item.path else "")
            reasons.add(f"{location}: recorded {exact(item.value)}; candidate {exact(candidate_value) if present else 'absent'}")
    return tuple(sorted(reasons))


def review_selection(snapshot: Snapshot) -> tuple[str, ...]:
    return tuple(
        address
        for address, entry in sorted(snapshot.entries.items())
        if entry.text("kind") == "decision" and review_changes(snapshot, address)
    )


def related_decisions(snapshot: Snapshot, address: str) -> tuple[str, ...]:
    """Find review cards for this entry, including dependencies retained in past receipts."""
    related = {address} if snapshot.entries[address].text("kind") == "decision" else set()
    for identity, entry in snapshot.entries.items():
        if entry.text("kind") != "decision":
            continue
        targets = set(entry.strings("applies_to")) | set(entry.strings("uses"))
        for option in entry.options():
            sets = thaw_value(option.sets())
            targets.update(sets if isinstance(sets, dict) else ())
            targets.update(item.text("call") for item in option.records("accepts"))
        if any(target.partition("#")[0] == address for target in targets):
            related.add(identity)
    for event in snapshot.history.events.values():
        if event.text("operation") != "answer":
            continue
        targets = set(event.child("before").data) | set(event.child("receipt").child("targets").data)
        if any(target.partition("#")[0] == address for target in targets):
            related.add(event.child("choice").text("decision"))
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
