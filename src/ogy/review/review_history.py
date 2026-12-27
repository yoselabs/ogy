"""Read-only review selection and disclosure of immutable recorded choices."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from ogy.check.approvals import current_content, matches
from ogy.check.readiness import exact
from ogy.check.work import decision_work
from ogy.effective.assignments import answer_states, effective_answers, effective_snapshot, prescriptions
from ogy.effective.candidates import decision_body
from ogy.effective.postponement import not_yet_due
from ogy.entries.field_fills import bind_options
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Record, ShapeError, Value, record_data, same_literal
from ogy.entries.values import is_missing
from ogy.events.history_writes import CARD, choices_of, chosen_option, field_path
from ogy.review.inspections import binding_value
from ogy.review.review_dependencies import question_targets, retained_targets

if TYPE_CHECKING:
    from collections.abc import Callable

    from ogy.entries.model import EffectiveAnswer, Prescription
    from ogy.storage.snapshot import Snapshot

# A reason and a source are not the question: `because`, `src` and the agent's `proposal` may change under an answer
# without reopening it (owner, 2026-12-20: src-not-bound).
NOT_THE_QUESTION = frozenset({"proposal", "because", "src"})
NOT_THE_TARGET = frozenset({"because", "src"})


@dataclass(frozen=True)
class ReviewBase:
    """Whole-base facts every card needs; computed once per snapshot, never per decision."""

    answers: tuple[EffectiveAnswer, ...]
    active: Snapshot
    reasons: dict[str, set[str]]
    prescribed: tuple[Prescription, ...]


def review_base(snapshot: Snapshot) -> ReviewBase:
    answers = effective_answers(snapshot)
    reasons: dict[str, set[str]] = {}
    for item in decision_work(snapshot, answers):
        owner, _, reason = item.subject.partition("#")
        reasons.setdefault(owner, set()).add(reason)
    return ReviewBase(answers, effective_snapshot(snapshot), reasons, tuple(prescriptions(snapshot)))


def review_changes(snapshot: Snapshot, address: str, base: ReviewBase | None = None) -> tuple[str, ...]:
    """Explain reopened meaning using current work, reviewed choices and receipt baselines."""
    base = base or review_base(snapshot)
    return tuple(sorted({*base.reasons.get(address, ()), *recorded_changes(snapshot, address, base)}))


def recorded_changes(snapshot: Snapshot, address: str, base: ReviewBase) -> set[str]:
    """Why the recorded answers no longer hold, apart from the decision's own work rows."""
    answers, active = base.answers, base.active
    reasons: set[str] = set()
    for answer in answers:
        if answer.decision == address:
            reasons.update(answer_changes(snapshot, active, answer))
            reasons.update(permission_changes(snapshot, answer))
    for item in base.prescribed:
        if item.decision == address and not matches(current_content(snapshot, item.target, item.path), item.value):
            present, candidate_value = current_content(snapshot, item.target, item.path)
            location = item.target + ("." + ".".join(item.path) if item.path else "")
            reasons.add(f"{location}: recorded {exact(item.value)}; candidate {exact(candidate_value) if present else 'absent'}")
    return reasons


def changed_cards(snapshot: Snapshot) -> tuple[str, ...]:
    """The answered cards of the review selection that are open because their recorded answer no longer holds."""
    base = review_base(snapshot)
    answered = sorted({answer.decision for answer in base.answers} & snapshot.entries.keys())
    return tuple(address for address in answered if recorded_changes(snapshot, address, base))


def settlements(snapshot: Snapshot) -> dict[str, str]:
    """Each answer a settlement chose, to the version of its card that the latest such settlement left."""
    found = snapshot.history.memo.get("settled cards")
    if found is None:
        seen: dict[str, str] = {}
        found = snapshot.history.memo["settled cards"] = seen
        events = snapshot.history.events.values()
        for event in sorted((e for e in events if e.text("operation") == "resolve"), key=lambda e: e.text("at")):
            for choice in choices_of(event):
                card = choice.text("target")
                if field_path(choice) == CARD and event.child("after").value(card) is not None:
                    seen.update(dict.fromkeys(chosen_option(choice).strings("events"), event.child("after").text(card)))
    assert isinstance(found, dict)  # noqa: S101 - the memo holds what was stored above
    return found


def question_seen(snapshot: Snapshot, answer: EffectiveAnswer, event: Record) -> tuple[Record, Record]:
    """The card as the answer saw it, and as the owner last had it in front of them: a settlement that chose the answer showed
    what the other line had added meanwhile."""

    def stored(ref: str) -> Record:
        return Record(snapshot.history.resolve(answer.decision, ref, snapshot.entries))

    before = stored(event.child("before").text(answer.decision))
    after = settlements(snapshot).get(answer.id)
    return before, before if after is None else stored(after)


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
    _, before = question_seen(snapshot, answer, event)
    old = {key: value for key, value in record_data(decision_body(before)).items() if key not in NOT_THE_QUESTION}
    new = {key: value for key, value in record_data(decision_body(entry)).items() if key not in NOT_THE_QUESTION}
    old_options: list[Value] = [record_data(option) for option in bind_options(before, supplied)]
    new_options: list[Value] = [record_data(option) for option in options]
    if not same_literal(old, new) or not same_literal(old_options, new_options):
        reasons.add(f"question meaning differs from {answer.id}")
    return reasons | dependency_changes(snapshot, active, answer)


def permission_source(snapshot: Snapshot, answer: EffectiveAnswer) -> tuple[str, str] | None:
    """The decision and option whose permission this answer was given under, if it was."""
    event = snapshot.history.events.get(answer.id)
    source = snapshot.history.events.get(event.text("delegated")) if event and event.has("delegated") else None
    return None if source is None else (source.child("choice").text("decision"), source.child("choice").text("option"))


def permission_changes(snapshot: Snapshot, answer: EffectiveAnswer) -> set[str]:
    """An answer given under a permission rests on the answer that granted it: asked again once that decision holds another option.

    The grant is compared, not its event: confirming or flipping back the granting decision keeps the permission."""
    event = snapshot.history.events.get(answer.id)
    granted = permission_source(snapshot, answer)
    if event is None or granted is None:
        return set()
    decision, option = granted
    given = event.child("receipt").child("authority").child(answer.decision).child("grants").child(event.text("delegated"))
    held = next((a for a in effective_answers(snapshot) if a.decision == decision), None)
    if held and held.option.text("id") == option and fingerprint(held.option.child("delegates").data) == given.text("fingerprint"):
        return set()
    now = held.option.text("id") if held else "unanswered"
    return {f"permission from {decision}={option} is gone: {decision} is now {now}"}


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
    reasons: set[str] = set()
    previous = retained_targets(event, address)
    current_targets = question_targets(active, entry)
    rewritten = snapshot.history.rewritten()
    withdrawn = snapshot.history.freed() - snapshot.entries.keys()
    previous, current_targets = previous - withdrawn, current_targets - withdrawn
    reviewed = previous
    answered, settled = question_seen(snapshot, answer, event)
    if settled is not answered:  # what only the added options rest on was not there to review
        previous = previous | (question_targets(active, settled) - question_targets(active, answered))
    if event.child("before").value(address) in rewritten.values():  # the form the owner answered, not the live one: later edits keep it
        previous = previous | current_targets  # the question took over what a withdrawn rule applied to
    if current_targets != previous:
        old_members: list[Value] = [*sorted(previous)]
        new_members: list[Value] = [*sorted(current_targets)]
        reasons.add(f"dependency membership changed since {answer.id}: {exact(old_members)} -> {exact(new_members)}")
    written = set(event.child("after").data) - {address}
    for target in sorted(reviewed):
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
        if isinstance(expected_ref, str):  # a move rewrote the citation only: the reviewed content is its rewritten form
            expected_ref = rewritten.get(expected_ref, expected_ref)
        if current_ref != expected_ref and not reason_only_change(snapshot, event, target, expected_ref, value):
            reasons.add(f"{target} changed since {answer.id}")
    return reasons


def reason_only_change(snapshot: Snapshot, event: Record, target: str, expected_ref: Value, current: Value) -> bool:
    """A cited whole entry whose only difference from its stored image is `because` or `src` is the same thing cited."""
    root = target.partition("#")[0]
    # The stored record's own fingerprint; the receipt's covers its effective view. An answer holds an image only for what it wrote,
    # so a cited entry it did not write falls back to the receipt's fingerprint (resolve raises when that is not stored content).
    image = event.child("before").value(root)
    image = image if isinstance(image, str) else expected_ref
    if target != root or not isinstance(image, str) or not isinstance(expected_ref, str) or not isinstance(current, dict):
        return False
    try:
        stored = snapshot.history.resolve(root, image, snapshot.entries)
    except ValueError:
        return False
    restored = {key: value for key, value in current.items() if key not in NOT_THE_TARGET}
    restored |= {key: stored[key] for key in NOT_THE_TARGET if key in stored}
    return fingerprint(restored) == expected_ref


def review_selection(snapshot: Snapshot, base: ReviewBase | None = None) -> tuple[str, ...]:
    base = base or review_base(snapshot)
    quiet = not_yet_due(snapshot)
    return tuple(
        address
        for address, entry in sorted(snapshot.entries.items())
        if entry.text("kind") == "decision" and address not in quiet and review_changes(snapshot, address, base)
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
    state_of = answer_states(snapshot)
    choices: list[Value] = []
    for identity, event in sorted(snapshot.history.events.items()):
        if event.text("operation") != "answer" or event.child("choice").text("decision") not in decisions:
            continue
        receipt = event.child("receipt")
        choices.append(
            {
                **{key: value for key, value in event.data.items() if key not in {"before", "after", "receipt"}},
                "id": identity,
                "status": state_of(identity),
                **(
                    {"option": record_data(snapshot.history.reviewed_option(event, snapshot.entries))}
                    if event.child("choice").has("option")
                    else {}
                ),
                "receipt": {"meaning": receipt.value("meaning"), "cards": receipt.value("cards")},
            }
        )
    return choices
