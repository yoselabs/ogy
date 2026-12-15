"""Pure reconstruction of the reviewed change from one choice to another."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, cast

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


def flattened(value: Value, path: tuple[str, ...] = ()) -> dict[tuple[str, ...], Value]:
    """Nonempty mappings contribute children; {} is the literal EMPTY sentinel."""
    if is_missing(value):
        return {}
    if isinstance(value, dict) and value:
        return {leaf: item for key, child in value.items() for leaf, item in flattened(child, (*path, key)).items()}
    return {path: value}


def rebuilt(leaves: dict[tuple[str, ...], Value]) -> Value:
    """Children win over EMPTY; no surviving path means an absent target."""
    result: Value = Unresolved.MISSING
    # Validation elsewhere refuses mixed scalar/mapping types at one path.
    for path, value in sorted(leaves.items()):
        if is_missing(value):
            continue
        if not path:
            result = {} if isinstance(value, dict) else value
            continue
        if is_missing(result):
            result = {}
        parent = cast("dict[str, Value]", result)
        for key in path[:-1]:
            child = parent.setdefault(key, {})
            parent = cast("dict[str, Value]", child)
        parent[path[-1]] = {} if isinstance(value, dict) else value
    return result


def restored_leaves(
    live: dict[tuple[str, ...], Value], chain: list[tuple[dict[tuple[str, ...], Value], dict[tuple[str, ...], Value]]]
) -> dict[tuple[str, ...], Value]:
    """Undo each leaf timeline only as far as its first gap."""
    paths = set(live).union(*(set(side) for pair in chain for side in pair))
    result: dict[tuple[str, ...], Value] = {}
    for path in paths:
        current = live.get(path, Unresolved.MISSING)
        for before, after in chain:
            if not same_literal(current, after.get(path, Unresolved.MISSING)):
                break
            current = before.get(path, Unresolved.MISSING)
        result[path] = current
    return result


def restored_value(snapshot: Snapshot, event_id: str, target: str) -> Value:
    """Unwind one predecessor chain, preserving edits between each pair of events."""
    live = flattened(content(snapshot, target))
    chain = []
    visited = set()
    while event_id not in visited:
        visited.add(event_id)
        require(event_id in snapshot.history.events, f"missing effective predecessor: {event_id}")
        event = snapshot.history.events[event_id]
        images = []
        for side in ("before", "after"):
            ref = event.child(side).value(target)
            image = snapshot.history.resolve(target, ref, snapshot.entries) if isinstance(ref, str) else Unresolved.MISSING
            images.append(flattened(image))
        chain.append((images[0], images[1]))
        previous = []
        for edge in event.records("supersedes"):
            if edge.text("target") != target:
                continue
            older = snapshot.history.events[edge.text("event")]
            if older.text("condition") != "pending" and older.child("choice").text("decision") == event.child("choice").text("decision"):
                previous.append(edge.text("event"))
        require(len(previous) <= 1, f"ambiguous effective predecessor for {target}")
        if not previous:
            break
        event_id = previous[0]
    else:
        message = "ambiguous effective predecessor: cycle"
        raise ValueError(message)
    return rebuilt(restored_leaves(live, chain))


def restored_entries(snapshot: Snapshot, predecessor: str) -> dict[str, Record]:
    entries = dict(snapshot.entries)
    fields = [item for item in prescriptions(snapshot) if item.answer == predecessor]
    for target in sorted({item.target for item in fields}):
        value = restored_value(snapshot, predecessor, target)
        if isinstance(value, dict):
            live = content(snapshot, target)
            if isinstance(live, dict):
                value = {**{key: item for key, item in live.items() if key in {"id", "kind", "area"}}, **value}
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
    if predecessors:
        require(predecessors[0].option.text("id") != option.text("id"), f"same option: {decision}#{option.text('id')}")
    supersedes: list[dict[str, Value]] = [
        {"event": a.id, "target": decision, "fields": [["options", a.option.text("id")]]} for a in (predecessors if pending else waiting)
    ]
    if pending:
        return AnswerTransition(snapshot, frozenset({decision, *incoming}), tuple(supersedes))
    if not predecessors:
        projected = option_snapshot(snapshot, option, decision)
        return AnswerTransition(projected, frozenset({decision, *incoming}), tuple(supersedes))
    prior = predecessors[0]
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
