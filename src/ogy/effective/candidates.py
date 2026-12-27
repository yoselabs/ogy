"""Parse candidate choices for validation and previews, without establishing effective policy."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import cast
lazy from collections.abc import Callable, Iterator

from ogy.entries.check_scope import per_snapshot
from ogy.entries.forks import implicated
from ogy.entries.identities import collision_key
from ogy.entries.model import EffectiveAnswer, Record, Value, record_data, same_literal
from ogy.entries.qualified_ids import collection_scope, part_keys
from ogy.entries.records import thaw_value
from ogy.entries.schema import IDENTITY, fields_of
from ogy.events.history_answers import reviewed_answers as history_answers
from ogy.events.returns import given_twice, verdict
from ogy.events.same_answer import counting_order
lazy from ogy.entries.qualified_ids import PartKey
lazy from ogy.events.history import History
lazy from ogy.storage.snapshot import LoadError, Snapshot


@dataclass(frozen=True)
class OptionProjection:
    """A candidate, or one answer's surviving prescription, with a stable traversal key."""

    owner: str
    option: Record
    answer: str | tuple[str, str] | None = None
    reviewed: bool = False

    @property
    def choice(self) -> tuple[str, str]:
        return self.owner, self.option.text("id")

    @property
    def key(self) -> tuple[str, str, str | tuple[str, str] | None]:
        return *self.choice, self.answer

    def same_effect(self, other: OptionProjection) -> bool:
        return self.choice == other.choice and same_literal(thaw_value(self.option.sets()), thaw_value(other.option.sets()))


def projection_steps(
    snapshot: Snapshot,
    sources: Callable[[Snapshot], Iterator[OptionProjection]],
    *,
    parent: Snapshot | None = None,
    applied: OptionProjection | None = None,
    creation_history: History | None = None,
) -> Iterator[tuple[OptionProjection, Snapshot]]:
    """Project changed origins once per distinct resulting state, including identity reservations."""
    previous = {item.key: item for item in sources(parent)} if parent else {}
    emitted: dict[tuple[str, str], list[Snapshot]] = {}
    for item in sources(snapshot):
        earlier = previous.get(item.key)
        unchanged = item.reviewed if parent is None else earlier is not None and item.same_effect(earlier)
        if unchanged:
            continue
        before = parent if parent is not None and applied is not None and applied.choice == item.choice else snapshot
        projected = option_snapshot(before, item.option, item.owner, answer=item.answer, creation_history=creation_history)
        if before is not snapshot and not same_projection(snapshot, projected):
            projected = option_snapshot(snapshot, item.option, item.owner, answer=item.answer, creation_history=creation_history)
        if same_projection(snapshot, projected):
            projected = snapshot
        peers = emitted.setdefault(item.choice, [])
        if any(same_projection(projected, peer) for peer in peers):
            continue
        peers.append(projected)
        yield item, projected


def same_projection(left: Snapshot, right: Snapshot) -> bool:
    """Compare exactly the state an option can change; caches and derived subject indexes are excluded."""
    return (
        left.reserved_ids == right.reserved_ids
        and left.allocated_ids == right.allocated_ids
        and left.reserved_parts == right.reserved_parts
        and left.errors == right.errors
        and left.entries.keys() == right.entries.keys()
        and all(
            entry is right.entries[address] or same_literal(record_data(entry), record_data(right.entries[address]))
            for address, entry in left.entries.items()
        )
    )


def proposal_options(entry: Record) -> list[Record]:
    """Inspect a candidate proposal without establishing an effective choice."""
    return entry.selected("proposal")


def decision_body(entry: Record) -> Record:
    return Record(entry.data)  # `data` already leaves out the options


def reviewed_history(snapshot: Snapshot) -> tuple[EffectiveAnswer, ...]:
    """One checking-input boundary; storage and returned saves derive only from history."""
    if snapshot.answers is not None:
        return snapshot.answers
    return per_snapshot(snapshot, ("reviewed-history",), lambda: history_answers(snapshot.history, snapshot.entries))


class CreationConflictError(ValueError):
    """Two effective events claim the same target's creation."""

    def __init__(self, target: str) -> None:
        self.target = target
        super().__init__(f"two answers record the creation of {target}")


def creations(history: History, *, excluded: set[str] | frozenset[str] = frozenset()) -> dict[str, tuple[str, str]]:
    """Map each created target to its effective creating answer event and decision."""
    excluded = frozenset(excluded) | history.set_aside
    memo_key = ("creations", excluded)
    if (cached := history.memo.get(memo_key)) is not None:
        return dict(cast("dict[str, tuple[str, str]]", cached))
    found: dict[str, tuple[str, str]] = {}
    displaced, heirs = root_supersessions(history, excluded)
    for key, event in history.events.items():
        if key in excluded:
            continue
        if event.text("operation") != "answer" or event.text("condition") == "pending":
            continue
        before, after = history.event_references(key)
        for target, ref in before.items():
            if ref is None and after.get(target) is not None:
                holder = key
                while (holder, target) in heirs:
                    holder = heirs[holder, target]
                if (holder, target) in displaced:
                    continue
                pair = (holder, event.child("choice").text("decision"))
                found[target] = named(history, target, after[target], found[target], pair) if target in found else pair
    history.memo[memo_key] = found
    return dict(found)


def named(history: History, target: str, ref: Value, kept: tuple[str, str], pair: tuple[str, str]) -> tuple[str, str]:
    """Which of two creations of `target`, each (answer, decision), is named as its creator; raises when they collide."""
    # One holder is both where a later answer confirmed both of one given twice. Otherwise the creation is the counted answer's.
    if kept[0] == pair[0] or given_twice(history, kept[0], pair[0]):
        return min(kept, pair, key=lambda item: counting_order(history.events[item[0]], item[0]))
    if history.event_references(kept[0])[1].get(target) == ref and settled(history, target):
        # Two questions created it alike and the person kept it: the same one is named whatever the order in time.
        return min(kept, pair, key=lambda item: (item[1], item[0]))
    raise CreationConflictError(target)


def root_supersessions(history: History, excluded: frozenset[str]) -> tuple[set[tuple[str, str]], dict[tuple[str, str], str]]:
    """The (event, target) pairs a later event replaced whole, and those an answer merely confirmed: the confirming answer then
    holds what the confirmed one created."""
    displaced: set[tuple[str, str]] = set()
    heirs: dict[tuple[str, str], str] = {}
    for key, event in history.events.items():
        answered = event.text("operation") == "answer" and event.text("condition") != "pending"
        withdrawn = event.text("operation") == "remove" and event.child("content").data  # a withdrawal that names its question
        if key in excluded or not (answered or withdrawn):
            continue
        for item in event.records("supersedes"):
            if item.value("fields") not in ([], [[]]):
                continue
            prior, target = item.text("event"), item.text("target")
            if answered and confirms(history, key, prior, target):
                heirs[prior, target] = key
            else:
                displaced.add((prior, target))
    return displaced, heirs


def confirms(history: History, key: str, prior: str, target: str) -> bool:
    """Whether the answer `key` repeated the answer `prior` and left `target` as it was."""
    if prior not in history.events or history.events[prior].text("operation") != "answer":
        return False
    before, after = history.event_references(key)
    was = before.get(target)
    chosen, earlier = history.events[key].child("choice"), history.events[prior].child("choice")
    same = all(chosen.text(name) == earlier.text(name) for name in ("decision", "option"))
    return same and was is not None and was == after.get(target)


def meets_reservations(snapshot: Snapshot, effects: dict[str, Value]) -> bool:
    """Whether an option writes an absent entry under a reserved id, or into an entry that holds a reserved part."""
    owners, identities = reservations_index(snapshot.reserved_ids, snapshot.reserved_parts)
    if not owners.isdisjoint(effects):
        return True
    return any(target not in snapshot.entries and collision_key(target.partition("/")[2]) in identities for target in effects)


@lru_cache(maxsize=8)
def reservations_index(ids: frozenset[str], parts: frozenset[tuple[str, str]]) -> tuple[frozenset[str], frozenset[str]]:
    """(entries that hold a reserved part, reserved ids folded): asked once per option of every card."""
    return frozenset(scope.partition("#")[0] for scope, _ in parts), frozenset(map(collision_key, ids))


def replay_patch(
    snapshot: Snapshot,
    history: History,
    target: str,
    patch: dict[str, Value],
    creation: tuple[str, str] | None,
    *,
    owner: str,
    answer: str | tuple[str, str] | None,
) -> dict[str, Value]:
    """Recover initial placement only when absent; existing placement belongs to move."""
    if "area" in patch and writes_its_own(snapshot, history, target, patch, owner):
        return {key: value for key, value in patch.items() if key != "area"}
    if creation is None or creation[1] != owner or (answer is not None and creation[0] != answer):
        return patch
    if target in snapshot.entries:
        return {key: value for key, value in patch.items() if key != "area"}
    if "area" in patch:
        return patch
    ref = history.events[creation[0]].child("after").text(target)
    recorded = Record(history.resolve(target, ref, snapshot.entries))
    return {"area": recorded.value("area"), **patch}


def writes_its_own(snapshot: Snapshot, history: History, target: str, patch: dict[str, Value], owner: str) -> bool:
    """Whether a creating option meets the entry an answer already made: also while that answer waits for the owner's choice
    between two, or after they took it back and kept the entry (ogy-9x9wu). Its area then places nothing."""
    entry = snapshot.entries.get(target)
    if entry is None or not owner:
        return False
    if target in snapshot.forks:
        return True
    makers = answer_creators(history).get(target, frozenset())
    if owner in makers:
        return True
    # Two questions created it apart and the owner kept one: the other's option must not leave the base broken.
    return bool(makers) and entry.value("area") == patch["area"] and settled(history, target)


def settled(history: History, target: str) -> bool:
    """Whether a settlement ever chose what `target` is."""
    return any(event.text("operation") == "resolve" and target in event.child("before").data for event in history.events.values())


def answer_creators(history: History) -> dict[str, frozenset[str]]:
    """Each target to the decisions any answer of which ever created it, set aside or not."""
    if (cached := history.memo.get("creators")) is not None:
        return cast("dict[str, frozenset[str]]", cached)
    found: dict[str, frozenset[str]] = {}
    for key, event in history.events.items():
        if event.text("operation") != "answer" or event.text("condition") == "pending":
            continue
        before, after = history.event_references(key)
        for target, ref in before.items():
            if ref is None and after[target] is not None:
                found[target] = found.get(target, frozenset()) | {event.child("choice").text("decision")}
    history.memo["creators"] = found
    return found


def created_by(history: History, decision: str, excluded: set[str] | frozenset[str]) -> set[str]:
    """The entries that leave with `decision`'s answer if no other answer holds them: those it is recorded to have created, and each
    one that another question creates too (an entry stays while any chosen answer writes it, whoever wrote it first)."""
    made = {target for target, (_, owner) in creations(history, excluded=excluded).items() if owner == decision}
    shared = {target for target, makers in answer_creators(history).items() if len(makers) > 1 and decision in makers}
    return made | {target for target in shared if settled(history, target)}


def patched_entries(snapshot: Snapshot, effects: dict[str, Value]) -> Iterator[tuple[str, Record, Record | None]]:
    """Each effect's baseline and resulting entry, using the same patch semantics as projection."""
    for target, patch in effects.items():
        kind, _, identity = target.partition("/")
        baseline = snapshot.entries.get(target, Record({"id": identity, "kind": kind}))
        produced = baseline.patched(Record(patch)) if isinstance(patch, dict) else snapshot.entries.get(target)
        yield target, baseline, None if patch is None else produced


def option_snapshot(
    snapshot: Snapshot,
    option: Record,
    owner: str = "",
    *,
    answer: str | tuple[str, str] | None = None,
    creation_history: History | None = None,
) -> Snapshot:
    placement_history = creation_history if creation_history is not None else snapshot.history
    created = creations(placement_history, excluded=implicated(snapshot)[1]) if owner else {}
    entries = dict(snapshot.entries)
    errors = list(snapshot.errors)
    raw = thaw_value(option.sets())
    effects = raw if isinstance(raw, dict) else {}
    effects = {
        target: replay_patch(snapshot, placement_history, target, patch, created.get(target), owner=owner, answer=answer)
        if isinstance(patch, dict)
        else patch
        for target, patch in effects.items()
    }
    asks = owner and meets_reservations(snapshot, effects)  # the loss calculation reads the whole history: only when it can matter
    back, out = verdict(placement_history, snapshot.entries, owner, option.text("id")) if asks else (frozenset(), frozenset())
    reserved = set(snapshot.reserved_ids) - {identity for scope, identity in back if scope == "entries"}
    parts = snapshot.reserved_parts - back
    origins = dict(snapshot.selection_origins)
    history = snapshot.history.reviewed(snapshot.entries)
    for target, baseline, produced in patched_entries(snapshot, effects):
        patch = effects[target]
        if target.partition("/")[0] == "decision" and target not in origins:
            origins[target] = Record(record_data(baseline), readonly=True)
        if patch is None:
            if target in entries:
                entries.pop(target)
                reserved.add(collision_key(target.partition("/")[2]))
        elif isinstance(patch, dict):
            if target not in entries and ("entries", collision_key(target.partition("/")[2])) in out:
                continue  # it stays out, and the rest of the answer goes through
            errors.extend(
                LoadError(target, f"{key} cannot be written through sets", key)
                for key in IDENTITY & patch.keys()
                if target in entries or key != "area"
            )
            if produced is not None:
                data = record_data(produced)
                kept = without_parts(target, data, record_data(baseline), out)
                entries[target] = produced if kept is data else Record(kept)
    return snapshot.derive(
        entries,
        effects,
        errors=errors,
        reserved_ids=frozenset(reserved),
        reserved_parts=parts,
        selection_origins=origins,
        history=history,
        hypothetical=True,
    )


def without_parts(address: str, data: dict[str, Value], before: dict[str, Value], out: frozenset[PartKey]) -> dict[str, Value]:
    """`data` without the removed parts it would bring back; a part the entry has in `before` is left alone. `data` itself if none."""
    kind = address.partition("/")[0]
    gone = (part_keys(data, kind, address, effects=False) & out) - part_keys(before, kind, address, effects=False)
    if not gone:
        return data
    kept = drop_parts(data, kind, address, gone)
    emptied = {name for name, value in kept.items() if value == {} != data[name] and name not in before}  # never there before
    return {name: value for name, value in kept.items() if name not in emptied}


def drop_parts(data: dict[str, Value], shape: str, owner: str, gone: set[PartKey]) -> dict[str, Value]:
    fields = fields_of(shape, strict=False)
    result = dict(data)
    for name, value in data.items():
        form = fields.get(name, "")
        nested = form.partition(":")[2]
        scope = collection_scope(owner, name)
        if form.startswith("map:") and isinstance(value, dict):
            result[name] = {key: item for key, item in value.items() if (scope, key) not in gone}
        elif form.startswith("list:") and isinstance(value, list):
            result[name] = [
                drop_parts(item, nested, f"{scope}/{item.get('id')}", gone) if isinstance(item, dict) else item
                for item in value
                if not (isinstance(item, dict) and (scope, item.get("id")) in gone)
            ]
    return result


def without_set(data: dict[str, Value], rule: str) -> dict[str, Value]:
    """An entry's data with `rule` out of every option's `sets`; an option left setting nothing loses the field."""
    result = dict(data)
    options = data.get("options")
    if isinstance(options, list):
        kept: list[Value] = []
        for option in options:
            sets = option.get("sets") if isinstance(option, dict) else None
            if isinstance(option, dict) and isinstance(sets, dict) and rule in sets:
                rest = {key: value for key, value in sets.items() if key != rule}
                kept.append({key: value for key, value in option.items() if key != "sets"} | ({"sets": rest} if rest else {}))
            else:
                kept.append(option)
        result["options"] = kept
    return result
