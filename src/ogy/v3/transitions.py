"""Pure reconstruction of the reviewed change from one choice to another."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from ogy.v3.assignments import effective_answers, effective_snapshot, pending_answers, prescribed_fields, prescriptions
from ogy.v3.candidates import option_snapshot, reviewed_history
from ogy.v3.history_events import require
from ogy.v3.identities import collision_key
from ogy.v3.model import Record, Value, record_data
from ogy.v3.records import thaw_value
from ogy.v3.values import Unresolved, is_missing, same_literal

if TYPE_CHECKING:
    from collections.abc import Iterator

    from ogy.v3.history import History
    from ogy.v3.snapshot import Snapshot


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


def restore(value: Value, path: tuple[str, ...], baseline: Value) -> Value:
    """Restore a leaf or mapping presence without claiming independent descendants."""
    if not path:
        if isinstance(value, dict) and isinstance(baseline, dict):
            return value
        if isinstance(value, dict) and is_missing(baseline):
            return value or baseline
        return baseline
    result = dict(value) if isinstance(value, dict) else {}
    key, *tail = path
    restored = restore(result.get(key, Unresolved.MISSING), tuple(tail), baseline)
    if is_missing(restored):
        result.pop(key, None)
    else:
        result[key] = restored
    return result


def original_value(snapshot: Snapshot, event_id: str, target: str, path: tuple[str, ...]) -> Value:
    """Follow explicit predecessors only while this path was continuously prescribed."""
    visited = set()
    while event_id not in visited:
        visited.add(event_id)
        require(event_id in snapshot.history.events, f"missing effective predecessor: {event_id}")
        event = snapshot.history.events[event_id]
        previous = []
        for edge in event.records("supersedes"):
            fields = edge.value("fields")
            paths = fields if isinstance(fields, list) and fields else [[]]
            if edge.text("target") != target or not any(isinstance(p, list) and list(path[: len(p)]) == p for p in paths):
                continue
            older = snapshot.history.events[edge.text("event")]
            sets = thaw_value(snapshot.history.reviewed_option(older, snapshot.entries).sets())
            if isinstance(sets, dict) and target in sets and any(p == path for p, _ in prescribed_fields(sets[target])):
                previous.append(edge.text("event"))
        require(len(previous) <= 1, f"ambiguous effective predecessor for {target}")
        if not previous:
            ref = event.child("before").value(target)
            value = snapshot.history.resolve(target, ref, snapshot.entries) if isinstance(ref, str) else Unresolved.MISSING
            return at(value, path)
        event_id = previous[0]
    message = "ambiguous effective predecessor: cycle"
    raise ValueError(message)


def restored_entries(snapshot: Snapshot, predecessor: str) -> dict[str, Record]:
    entries = dict(snapshot.entries)
    fields = [item for item in prescriptions(snapshot) if item.answer == predecessor]
    for target in sorted({item.target for item in fields}):
        value = content(snapshot, target)
        for item in sorted((item for item in fields if item.target == target), key=lambda item: -len(item.path)):
            value = restore(value, item.path, original_value(snapshot, predecessor, target, item.path))
        initial = snapshot.history.events[predecessor].child("before").value(target)
        after = snapshot.history.events[predecessor].child("after").value(target)
        created = snapshot.history.resolve(target, after, snapshot.entries) if isinstance(after, str) else {}
        placement_unchanged = isinstance(value, dict) and same_literal(value.get("area"), created.get("area"))
        if initial is None and isinstance(value, dict) and value.keys() <= {"id", "kind", "area"} and placement_unchanged:
            value = Unresolved.MISSING
        if isinstance(value, dict):
            entries[target] = Record(value)
        elif is_missing(value):
            entries.pop(target, None)
    return entries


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
            prescribed = target in incoming and any(p == path or (not p and v is None) for p, v in prescribed_fields(incoming[target]))
            classification = "retained" if same_literal(a, b) else "replaced" if prescribed else "reverted"
            effects.append(TransitionEffect(target, path, a, b, classification))
    return tuple(effects)


def answer_transition(snapshot: Snapshot, decision: str, option: Record) -> AnswerTransition:
    """Compute the card and activation result without adding history or permanent prescriptions."""
    require(not any(a.decision == decision for a in pending_answers(snapshot)), f"pending answer: {decision}; slice 24 is not built")
    predecessors = [a for a in effective_answers(snapshot) if a.decision == decision]
    require(len(predecessors) <= 1, f"ambiguous effective predecessor: {decision}")
    require(
        bool(predecessors) or not any(a.decision == decision for a in reviewed_history(snapshot)),
        f"missing effective predecessor: {decision}",
    )
    raw = thaw_value(option.sets())
    incoming = raw if isinstance(raw, dict) else {}
    if not predecessors:
        projected = option_snapshot(snapshot, option, decision)
        return AnswerTransition(projected, frozenset({decision, *incoming}))
    prior = predecessors[0]
    require(prior.option.text("id") != option.text("id"), f"same option: {decision}#{option.text('id')}")
    fields = [item for item in prescriptions(snapshot) if item.answer == prior.id]
    targets = {item.target for item in fields} | set(incoming)
    require(
        not any(t not in snapshot.entries and collision_key(t.partition("/")[2]) in snapshot.reserved_ids for t in targets),
        f"restoring a retired identity: {decision}",
    )
    require(
        not any(isinstance(patch, dict) and "area" in patch and target in snapshot.entries for target, patch in incoming.items()),
        f"sibling option would move placement: {decision}; only move owns placement",
    )
    restored = replace(snapshot, entries=restored_entries(snapshot, prior.id))
    projected = option_snapshot(restored, option, decision)
    displaced = {item.target for item in fields}
    supersedes: list[dict[str, Value]] = [
        {"event": prior.id, "target": target, "fields": [] if target in displaced else [["options", prior.option.text("id")]]}
        for target in sorted({decision, *displaced})
    ]
    return AnswerTransition(
        projected,
        frozenset({decision, *targets}),
        tuple(supersedes),
        classified_effects(snapshot, projected, targets, incoming),
        prior.id,
        prior.option.text("id"),
        tuple(sorted((item.target, item.path) for item in fields)),
    )


def incoming_transitions(snapshot: Snapshot, history: History) -> Iterator[tuple[Record, AnswerTransition]]:
    """Locate incoming changes of effective choices; first-time answers use ordinary projection."""
    previous = {a.decision: a for a in effective_answers(snapshot)}
    for key, event in history.events.items():
        if key in snapshot.history.events or event.text("operation") != "answer" or event.text("condition") == "pending":
            continue
        decision = event.child("choice").text("decision")
        prior = previous.get(decision)
        if prior is None:
            continue
        option = history.reviewed_option(event, snapshot.entries)
        if prior.option.text("id") != option.text("id"):
            yield event, answer_transition(snapshot, decision, option)


def transition_projection(snapshot: Snapshot, authority: Snapshot) -> Snapshot:
    """One-time reversals supply the baseline for reservations and generated operations too."""
    for _, transition in incoming_transitions(snapshot, authority.history):
        snapshot = transition.apply(snapshot)
    return effective_snapshot(replace(authority, entries=snapshot.entries))
