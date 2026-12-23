"""Pure reconstruction of the reviewed change from one choice to another."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from ogy.effective.assignments import effective_answers, effective_snapshot, pending_answers, prescribed_fields, prescriptions
from ogy.effective.candidates import option_snapshot, reviewed_history
from ogy.entries.identities import collision_key
from ogy.entries.model import EffectiveAnswer, Record, Value, record_data
from ogy.entries.records import thaw_value
from ogy.entries.values import Unresolved, same_literal
from ogy.events.history_events import require
from ogy.review.base_projection import projected_entries, require_bases

if TYPE_CHECKING:
    from collections.abc import Iterator

    from ogy.events.history import History
    from ogy.storage.snapshot import Snapshot


@dataclass(frozen=True)
class TransitionEffect:
    target: str
    path: tuple[str, ...]
    before: Value
    after: Value
    classification: str


@dataclass(frozen=True)
class AnswerTransition:
    snapshot: Snapshot
    targets: frozenset[str]
    supersedes: tuple[dict[str, Value], ...] = ()
    effects: tuple[TransitionEffect, ...] = ()
    predecessor: str = ""
    previous_option: str = ""
    displaced_paths: tuple[tuple[str, tuple[str, ...]], ...] = ()

    def apply(self, snapshot: Snapshot) -> Snapshot:
        entries = dict(snapshot.entries)
        for target in self.targets:
            if target in self.snapshot.entries:
                entries[target] = self.snapshot.entries[target]
            else:
                entries.pop(target, None)
        return replace(snapshot, entries=entries)


def at(value: Value, path: tuple[str, ...]) -> Value:
    for key in path:
        value = value.get(key, Unresolved.MISSING) if isinstance(value, dict) else Unresolved.MISSING
    return value


def content(snapshot: Snapshot, target: str) -> Value:
    entry = snapshot.entries.get(target)
    return record_data(entry) if entry is not None else Unresolved.MISSING


def classified_effects(
    snapshot: Snapshot, projected: Snapshot, targets: set[str], incoming: dict[str, Value]
) -> tuple[TransitionEffect, ...]:
    effects = []
    for target in sorted(targets):
        before, after = content(snapshot, target), content(projected, target)
        paths = {
            p for value in (before, after) for p, v in prescribed_fields(value) if not isinstance(v, dict) or same_literal(at(value, p), {})
        }
        for path in sorted(paths):
            a, b = at(before, path), at(after, path)
            if path in {("id",), ("kind",)}:
                continue
            prescribed = target in incoming and any(
                p == path or (v is None and path[: len(p)] == p) for p, v in prescribed_fields(incoming[target])
            )
            classification = "retained" if same_literal(a, b) else "replaced" if prescribed else "reverted"
            effects.append(TransitionEffect(target, path, a, b, classification))
    return tuple(effects)


def answer_transition(snapshot: Snapshot, decision: str, option: Record, *, pending: bool = False) -> AnswerTransition:
    """Compute the card and activation result without adding history or permanent prescriptions."""
    waiting = [a for a in pending_answers(snapshot) if a.decision == decision]
    require(len(waiting) <= 1, f"ambiguous pending answers: {decision}")
    if pending and waiting:
        message = f"pending answer already exists: {decision} {waiting[0].id}"
        raise ValueError(message)
    predecessors = [a for a in effective_answers(snapshot) if a.decision == decision]
    require(len(predecessors) <= 1, f"ambiguous effective predecessor: {decision}")
    require(
        bool(predecessors) or not any(a.effective and a.decision == decision for a in reviewed_history(snapshot)),
        f"missing effective predecessor: {decision}",
    )
    raw = thaw_value(option.sets())
    incoming = raw if isinstance(raw, dict) else {}
    if predecessors and pending:
        require(predecessors[0].option.text("id") != option.text("id"), f"same option: {decision}#{option.text('id')}")
    held = {item.target for a in predecessors for item in prescriptions(snapshot) if item.answer == a.id}
    require_bases(snapshot, set(incoming) | held)
    supersedes: list[dict[str, Value]] = [
        {"event": a.id, "target": decision, "fields": [["options", a.option.text("id")]]} for a in (predecessors if pending else waiting)
    ]
    if pending:
        # A pending account also observes the targets its effective answer holds: it shows what was edited meanwhile.
        return AnswerTransition(snapshot, frozenset({decision, *incoming, *held}), tuple(supersedes))
    if not predecessors:
        projected = option_snapshot(snapshot, option, decision)
        return AnswerTransition(projected, frozenset({decision, *incoming}), tuple(supersedes))
    prior = predecessors[0]
    fields = [item for item in prescriptions(snapshot) if item.answer == prior.id]
    targets = {item.target for item in fields} | set(incoming)
    if prior.option.text("id") == option.text("id"):
        return confirmation(snapshot, decision, option, prior)
    require(
        not any(t not in snapshot.entries and collision_key(t.partition("/")[2]) in snapshot.reserved_ids for t in targets),
        f"restoring a retired identity: {decision}",
    )
    require(
        not any(isinstance(patch, dict) and "area" in patch and target in snapshot.entries for target, patch in incoming.items()),
        f"sibling option would move placement: {decision}; only move owns placement",
    )
    restored = projected_entries(snapshot, prior.id, targets, incoming)
    projected = option_snapshot(restored, option, decision)
    displaced = {item.target for item in fields}
    ordinary: list[dict[str, Value]] = [
        {"event": prior.id, "target": target, "fields": [] if target in displaced else [["options", prior.option.text("id")]]}
        for target in sorted({decision, *displaced})
    ]
    return AnswerTransition(
        projected,
        frozenset({decision, *targets}),
        tuple(ordinary + supersedes),
        classified_effects(snapshot, projected, targets, incoming),
        prior.id,
        prior.option.text("id"),
        tuple(sorted((item.target, item.path) for item in fields)),
    )


def confirmation(snapshot: Snapshot, decision: str, option: Record, prior: EffectiveAnswer) -> AnswerTransition:
    """The owner repeats the option in force: nothing is restored or displaced, and a pending answer stays pending."""
    raw = thaw_value(option.sets())
    incoming = raw if isinstance(raw, dict) else {}
    targets = {item.target for item in prescriptions(snapshot) if item.answer == prior.id} | set(incoming)
    require(decision not in targets, f"option prescribes its own decision: {decision}#{option.text('id')}; answer it as a new choice")
    restored = projected_entries(snapshot, prior.id, targets, incoming)
    projected = option_snapshot(restored, option, decision)
    present = {target for target in targets if target in snapshot.entries}
    unchanged = all(same_literal(content(projected, target), content(snapshot, target)) for target in targets)
    require(unchanged, f"option changed since it was answered: {decision}#{option.text('id')}; answer it as a new choice")
    covered = sorted({decision, *present})
    ordinary: list[dict[str, Value]] = [
        {"event": prior.id, "target": target, "fields": [["options", prior.option.text("id")]] if target == decision else []}
        for target in covered
    ]
    return AnswerTransition(snapshot, frozenset(covered), tuple(ordinary))


def incoming_transitions(snapshot: Snapshot, history: History) -> Iterator[tuple[Record, AnswerTransition]]:
    """Locate effective switches and first activations that close pending accounts."""
    previous = {a.decision: a for a in effective_answers(snapshot)}
    for key, event in history.events.items():
        if key in snapshot.history.events or event.text("operation") != "answer" or event.text("condition") == "pending":
            continue
        decision = event.child("choice").text("decision")
        prior = previous.get(decision)
        if prior is None and not any(a.decision == decision for a in pending_answers(snapshot)):
            continue
        option = history.reviewed_option(event, snapshot.entries)
        if prior is None or prior.option.text("id") != option.text("id"):
            yield event, answer_transition(snapshot, decision, option)


def transition_projection(snapshot: Snapshot, authority: Snapshot) -> Snapshot:
    """One-time reversals supply the baseline for reservations and generated operations too."""
    for _, transition in incoming_transitions(snapshot, authority.history):
        snapshot = transition.apply(snapshot)
    return effective_snapshot(replace(authority, entries=snapshot.entries))
