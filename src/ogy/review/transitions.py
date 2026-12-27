"""Pure reconstruction of the reviewed change from one choice to another."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from ogy.effective.assignments import effective_answers, effective_snapshot, given_as, pending_answers, prescriptions
from ogy.effective.candidates import created_by, option_snapshot, reviewed_history, writes_its_own
from ogy.entries.fields import prescribed_fields, same_field_changed
from ogy.entries.forks import implicated
from ogy.entries.identities import collision_key
from ogy.entries.model import EffectiveAnswer, Record, Value, parse_fields, record_data
from ogy.entries.records import thaw_value
from ogy.entries.schema import IDENTITY
from ogy.entries.values import Unresolved, at, same_literal
from ogy.events.history_events import require
from ogy.events.returns import verdict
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
    returned: frozenset[tuple[str, str]] = frozenset()  # identities this change brings back

    def apply(self, snapshot: Snapshot) -> Snapshot:
        entries = dict(snapshot.entries)
        for target in self.targets:
            if target in self.snapshot.entries:
                entries[target] = self.snapshot.entries[target]
            else:
                entries.pop(target, None)
        ids = snapshot.reserved_ids - {identity for scope, identity in self.returned if scope == "entries"}
        return replace(snapshot, entries=entries, reserved_ids=ids, reserved_parts=snapshot.reserved_parts - self.returned)


def base_of(snapshot: Snapshot, target: str) -> Value:
    head = snapshot.history.head(target, snapshot.entries)
    return None if head is None else head[1]


def edited(base: Value) -> dict[str, Value]:
    """What was written by hand into an entry an answer created: its independent base, identity and emptied mappings aside."""
    if not isinstance(base, dict):
        return {}
    return {key: value for key, value in base.items() if key not in IDENTITY and holds_text(value)}


def holds_text(value: Value) -> bool:
    return any(holds_text(child) for child in value.values()) if isinstance(value, dict) else value is not None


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
            named = dict(prescribed_fields(incoming[target])) if target in incoming else {}
            prescribed = path in named or same_field_changed({path: b}, named)
            classification = "retained" if same_literal(a, b) else "replaced" if prescribed else "reverted"
            effects.append(TransitionEffect(target, path, a, b, classification))
    return tuple(effects)


def answer_transition(snapshot: Snapshot, decision: str, option: Record, *, pending: bool = False) -> AnswerTransition:
    """Compute the card and activation result without adding history or permanent prescriptions."""
    waiting = [a for a in pending_answers(snapshot) if a.decision == decision]
    require(len(waiting) <= 1, f"ambiguous postponed answers: {decision}")
    predecessors = [a for a in effective_answers(snapshot) if a.decision == decision]
    require(len(predecessors) <= 1, f"ambiguous effective predecessor: {decision}")
    require(
        bool(predecessors) or not any(a.effective and a.decision == decision for a in reviewed_history(snapshot)),
        f"missing effective predecessor: {decision}",
    )
    raw = thaw_value(option.sets())
    incoming = raw if isinstance(raw, dict) else {}
    held = {item.target for a in predecessors for item in prescriptions(snapshot) if item.answer == a.id}
    require_bases(snapshot, set(incoming) | held)
    supersedes: list[dict[str, Value]] = [
        {"event": key, "target": decision, "fields": [["options", a.option.text("id")] if a.option.has("id") else ["options"]]}
        for a in ((*predecessors, *waiting) if pending else waiting)
        for key in given_as(snapshot, a.id)
    ]
    if pending:
        # A postponement also observes the targets its effective answer holds: it shows what was edited meanwhile.
        return AnswerTransition(snapshot, frozenset({decision, *incoming, *held}), tuple(supersedes))
    if not predecessors:
        projected = option_snapshot(snapshot, option, decision)
        return AnswerTransition(projected, frozenset({decision, *incoming}), tuple(supersedes))
    prior = predecessors[0]
    fields = [item for item in prescriptions(snapshot) if item.answer == prior.id]
    targets = {item.target for item in fields} | set(incoming)
    if prior.option.text("id") == option.text("id"):
        confirmed = confirmation(snapshot, decision, option, prior)
        return replace(confirmed, supersedes=(*confirmed.supersedes, *supersedes))
    back, out = verdict(snapshot.history, snapshot.entries, decision, option.text("id"))
    known = {identity for scope, identity in back | out if scope == "entries"}
    reserved = {collision_key(name) for name in snapshot.reserved_ids} - known
    require(
        not any(t not in snapshot.entries and collision_key(t.partition("/")[2]) in reserved for t in incoming),
        f"restoring a retired identity: {decision}",
    )
    require(
        not any(
            isinstance(patch, dict)
            and "area" in patch
            and target in snapshot.entries
            and not (
                snapshot.entries[target].value("area") == patch["area"]
                and writes_its_own(snapshot, snapshot.history, target, patch, decision)
            )
            for target, patch in incoming.items()
        ),
        f"sibling option would move placement: {decision}; only move owns placement",
    )
    restored = projected_entries(snapshot, prior.id, targets, incoming)
    projected = option_snapshot(restored, option, decision)
    projected = created_entries(snapshot, projected, decision, predecessor=prior.id, incoming=incoming, back=back)
    displaced = {item.target for item in fields}
    ordinary: list[dict[str, Value]] = [
        {"event": key, "target": target, "fields": [] if target in displaced else [["options", prior.option.text("id")]]}
        for key in given_as(snapshot, prior.id)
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
        back,
    )


def created_entries(
    snapshot: Snapshot,
    projected: Snapshot,
    decision: str,
    *,
    predecessor: str,
    incoming: dict[str, Value],
    back: frozenset[tuple[str, str]],
) -> Snapshot:
    """An entry this decision created leaves whole when the new option no longer writes it, hand edits included (they stay in its
    kept copy), and comes back with those edits (ogy-hsyb3)."""
    made = created_by(snapshot.history, decision, implicated(snapshot)[1])
    others = {item.target for item in prescriptions(snapshot) if item.answer != predecessor}
    settled = {t for event in snapshot.history.events.values() if event.text("operation") == "resolve" for t in event.child("before").data}
    leaving = {
        target
        for target in made - others - incoming.keys()
        # Settled "as before", a stub holding only its identity would stay and could never be created again.
        if target in projected.entries
        and (edited(base_of(snapshot, target)) or (target in settled and record_data(projected.entries[target]).keys() <= IDENTITY))
    }
    entries = {target: entry for target, entry in projected.entries.items() if target not in leaving}
    for target in incoming:
        kind, _, identity = target.partition("/")
        if target in snapshot.entries or target not in entries or ("entries", collision_key(identity)) not in back:
            continue
        if edits := edited(base_of(snapshot, target)):
            entries[target] = entries[target].patched(Record(parse_fields(edits, kind, patch=True)))
    return projected.derive(entries, leaving | incoming.keys())


def confirmation(snapshot: Snapshot, decision: str, option: Record, prior: EffectiveAnswer) -> AnswerTransition:
    """The owner repeats the option in force: nothing is restored or displaced."""
    raw = thaw_value(option.sets())
    incoming = raw if isinstance(raw, dict) else {}
    targets = {item.target for item in prescriptions(snapshot) if item.answer == prior.id} | set(incoming)
    require(decision not in targets, f"option prescribes its own decision: {decision}#{option.text('id')}; answer it as a new choice")
    restored = projected_entries(snapshot, prior.id, targets, incoming)
    projected = option_snapshot(restored, option, decision)
    unchanged = all(same_literal(content(projected, target), content(snapshot, target)) for target in targets)
    require(unchanged, f"option changed since it was answered: {decision}#{option.text('id')}; answer it as a new choice")
    covered = sorted({decision, *targets})  # an entry it removed is absent before and after, and still its own
    ordinary: list[dict[str, Value]] = [
        {"event": key, "target": target, "fields": [["options", prior.option.text("id")]] if target == decision else []}
        for key in given_as(snapshot, prior.id)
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
