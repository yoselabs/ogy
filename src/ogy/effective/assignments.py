"""Compare effective sparse field prescriptions without inferring policy precedence."""

from __future__ import annotations

from dataclasses import replace
from functools import partial
from itertools import combinations
from typing import TYPE_CHECKING

from ogy.effective.candidates import (
    OptionProjection,
    creations,
    option_snapshot,
    reviewed_history,
)
from ogy.effective.links import Finding, walked
from ogy.effective.repeats import counted_once
from ogy.entries.check_scope import per_record, per_snapshot
from ogy.entries.directed_graph import cyclic_components
from ogy.entries.fields import prescribed_fields
from ogy.entries.fingerprints import fingerprint
from ogy.entries.forks import implicated
from ogy.entries.identities import collision_key
from ogy.entries.model import (
    EffectiveAnswer,
    EffectiveView,
    Prescription,
    Record,
    Unresolved,
    Value,
    duplicate_answer_ids,
    read_answers,
    same_literal,
)
from ogy.entries.qualified_ids import retired_keys
from ogy.entries.records import record_data, thaw_value
from ogy.entries.rules import Rule
from ogy.events.same_answer import twins

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from ogy.effective.links import Link
    from ogy.storage.snapshot import Snapshot


def build_effective_view(snapshot: Snapshot) -> EffectiveView:
    """Own answer selection, supersession and surviving option reconstruction."""
    targets, events = implicated(snapshot)
    standing = tuple(answer for answer in reviewed_history(snapshot) if answer.id not in events and answer.decision not in targets)
    history = snapshot.history
    read = partial(history.resolve, entries=snapshot.entries)
    reviewed, repeats = counted_once(
        history.events, standing, lambda first, other: twins(first, other, history.events, history.ancestors(), read)
    )
    answers = read_answers(reviewed)
    cycles = supersession_cycles(answers)
    fields = surviving_prescriptions(answers, cycles, placed(snapshot))
    pending = surviving_choices(tuple(answer for answer in reviewed if not answer.effective), cycles, [], successors=reviewed)
    answers = surviving_choices(answers, cycles, fields)
    return EffectiveView(
        answers,
        frozenset(cycles),
        tuple(fields),
        tuple(reconstruct_options(answers, fields)),
        tuple(sorted(pending, key=lambda a: a.id)),
        repeats,
    )


def surviving_choices(
    answers: tuple[EffectiveAnswer, ...],
    cycles: set[frozenset[str]],
    fields: list[Prescription],
    *,
    successors: tuple[EffectiveAnswer, ...] | None = None,
) -> tuple[EffectiveAnswer, ...]:
    """Displace choice metadata only at explicitly named decision fields."""
    displaced: dict[tuple[str, str], list[tuple[str, ...]]] = {}
    for successor in answers if successors is None else successors:
        for item in successor.supersedes:
            if successor.id != item.answer and not any({item.answer, successor.id} <= cycle for cycle in cycles):
                displaced.setdefault((item.answer, item.target), []).extend(item.fields)
    result = []
    prescribed = {item.answer for item in fields}
    for answer in answers:
        option = record_data(answer.option)
        parents = displaced.get((answer.id, answer.decision), [])
        choice = ("options", answer.option.text("id"))
        if answer.id not in prescribed and any(choice[: len(parent)] == parent for parent in parents):
            continue
        for field in ("accepts", "delegates"):
            path = ("options", answer.option.text("id"), field)
            if any(path[: len(parent)] == parent for parent in parents):
                option.pop(field, None)
        result.append(replace(answer, option=Record(option)))
    return tuple(result)


def projection(snapshot: Snapshot) -> EffectiveView:
    """Cache immutable reviewed evidence; candidate options never select effective answers."""
    source = snapshot.answers
    previous = snapshot.answer_source
    if snapshot.effective_view is None or previous is None or source is not previous[0] or snapshot.history is not previous[1]:
        snapshot.effective_view = build_effective_view(snapshot)
        snapshot.answer_source = (source, snapshot.history)
    return snapshot.effective_view


def effective_content(snapshot: Snapshot, address: str) -> Value:
    """Bind decision meaning to surviving prescriptions, never mutable candidate choices."""
    entry = snapshot.subjects.get(address)
    if entry is None:
        return Unresolved.MISSING
    if entry.text("kind") != "decision":
        return entry.data
    effective: list[Value] = [
        {"answer": item.answer, "target": item.target, "path": list(item.path), "value": item.value}
        for item in prescriptions(snapshot)
        if item.decision == address
    ]
    effective.extend(
        {"answer": answer.id, "field": field, "value": answer.option.value(field)}
        for answer in effective_answers(snapshot)
        if answer.decision == address
        for field in ("accepts", "delegates")
        if answer.option.has(field)
    )
    return {
        **{key: value for key, value in entry.data.items() if key not in {"options", "proposal"}},
        "effective": sorted(effective, key=fingerprint),
    }


def effective_answers(snapshot: Snapshot) -> tuple[EffectiveAnswer, ...]:
    return projection(snapshot).answers


def pending_answers(snapshot: Snapshot) -> tuple[EffectiveAnswer, ...]:
    return projection(snapshot).pending


def given_as(snapshot: Snapshot, answer: str) -> tuple[str, ...]:
    """The counted answer `answer` with each answer that gave the same one."""
    return answer, *projection(snapshot).repeats.get(answer, ())


def answer_states(snapshot: Snapshot) -> Callable[[str], str]:
    """An answer event's state: in a clash, set aside by a resolve, pending, effective or superseded; callers word it for their reader."""
    effective = {key for answer in effective_answers(snapshot) for key in given_as(snapshot, answer.id)}
    pending = {key for answer in pending_answers(snapshot) for key in given_as(snapshot, answer.id)}
    forked, aside = implicated(snapshot)[1], snapshot.history.set_aside
    return lambda key: (
        "in a clash"
        if key in forked
        else "set aside"
        if key in aside
        else "pending"
        if key in pending
        else "effective"
        if key in effective
        else "superseded"
    )


def supersession_cycles(answers: tuple[EffectiveAnswer, ...]) -> set[frozenset[str]]:
    duplicates = duplicate_answer_ids(answers)
    if duplicates:
        message = f"duplicate answer id {', '.join(duplicates)}"
        raise ValueError(message)
    edges = {answer.id: {item.answer for item in answer.supersedes if item.fields} for answer in answers}
    return cyclic_components(edges)


def prescriptions(snapshot: Snapshot) -> list[Prescription]:
    return list(projection(snapshot).prescriptions)


def proposed_prescriptions(snapshot: Snapshot) -> list[Prescription]:
    """Compare a hypothetical candidate rewrite against its immutable reviewed prescription."""
    proposed = []
    for answer in effective_answers(snapshot):
        original = snapshot.selection_origins.get(answer.decision)
        current = snapshot.entries.get(answer.decision)
        before = [option for option in original.options() if option.text("id") == answer.option.text("id")] if original else []
        after = [option for option in current.options() if option.text("id") == answer.option.text("id")] if current else []
        rewritten = len(before) == len(after) == 1 and before[0] != after[0]
        proposed.append(replace(answer, option=after[0]) if rewritten else answer)
    return surviving_prescriptions(tuple(proposed), set(projection(snapshot).cycles), placed(snapshot))


def surviving_prescriptions(
    answers: tuple[EffectiveAnswer, ...], cycles: set[frozenset[str]], placed: frozenset[tuple[str, str, str]] = frozenset()
) -> list[Prescription]:
    displaced = [
        (supersession.answer, supersession.target, path)
        for answer in answers
        for supersession in answer.supersedes
        if supersession.answer != answer.id and not any({answer.id, supersession.answer} <= cycle for cycle in cycles)
        for path in supersession.fields
    ]
    return [
        Prescription(answer.id, answer.decision, target, path, value)
        for answer in answers
        for effects in (thaw_value(answer.option.sets()),)
        if isinstance(effects, dict)
        for target, patch in effects.items()
        for path, value in prescribed_fields(patch)
        if not (path == ("area",) and (answer.id, answer.decision, target) in placed)
        if not any(old == answer.id and address == target and path[: len(field)] == field for old, address, field in displaced)
    ]


def placed(snapshot: Snapshot) -> frozenset[tuple[str, str, str]]:
    return frozenset(
        (event, decision, target) for target, (event, decision) in creations(snapshot.history, excluded=implicated(snapshot)[1]).items()
    )


def effective_snapshot(snapshot: Snapshot) -> Snapshot:
    """Apply the full surviving prescription view through the shared option projection."""
    for answer, (owner, option) in surviving_answers(snapshot):
        snapshot = option_snapshot(snapshot, option, owner, answer=answer.id)
    return snapshot


def surviving_answers(snapshot: Snapshot) -> Iterator[tuple[EffectiveAnswer, tuple[str, Record]]]:
    """Each effective answer with its surviving (owner, option) prescription, strictly paired in answer order."""
    return zip(effective_answers(snapshot), prescribed_options(snapshot), strict=True)


def prescribed_options(snapshot: Snapshot) -> Iterator[tuple[str, Record]]:
    """Reconstruct only surviving fields for the schema-typed reference walker."""
    yield from projection(snapshot).options


def reconstruct_options(
    answers: tuple[EffectiveAnswer, ...], fields: list[Prescription], *, only_setting: bool = False
) -> Iterator[tuple[str, Record]]:
    """Each answer's surviving option. `only_setting`: skip the answers that set nothing, except the last (the replay then still ends
    in a projection); replaying every answer of a large base per call is what made a read of one entry take minutes."""
    patches: dict[tuple[str, str], dict[str, Value]] = {(answer.id, answer.decision): {} for answer in answers}
    for item in fields:
        targets = patches.setdefault((item.answer, item.decision), {})
        if not item.path:
            targets[item.target] = {} if isinstance(item.value, dict) else item.value
            continue
        current = targets.setdefault(item.target, {})
        for key in item.path[:-1]:
            if isinstance(current, dict):
                current = current.setdefault(key, {})
        if isinstance(current, dict):
            current[item.path[-1]] = {} if isinstance(item.value, dict) else item.value
    options = {answer.id: answer.option for answer in answers}
    last = next(reversed(patches), None)
    for (answer, decision), targets in patches.items():
        if only_setting and not targets and (answer, decision) != last:
            continue
        yield decision, Record({"id": options[answer].text("id"), "sets": targets}, readonly=True)


def projection_sources(snapshot: Snapshot) -> Iterator[OptionProjection]:
    """One source list for checks and inspection, preserving candidate and prescription origins."""
    yield from per_snapshot(snapshot, ("projection-sources",), lambda: tuple(build_projection_sources(snapshot)))


def build_projection_sources(snapshot: Snapshot) -> Iterator[OptionProjection]:
    answers = effective_answers(snapshot)
    reviewed: dict[str, list[OptionProjection]] = {}
    for answer in answers:
        reviewed.setdefault(answer.decision, []).append(OptionProjection(answer.decision, answer.option))
    for answer in reviewed_history(snapshot):
        if displaced_candidate(snapshot, answer):
            reviewed.setdefault(answer.decision, []).append(OptionProjection(answer.decision, answer.option))
    for owner, entry in snapshot.entries.items():
        if entry.text("kind") == "decision":
            parents = reviewed.get(owner, [])
            signature = tuple((parent.choice, fingerprint(thaw_value(parent.option.sets()))) for parent in parents)
            chosen = {parent.choice for parent in parents}
            for source in per_record(
                snapshot,
                entry,
                ("projection-sources", owner, signature),
                lambda owner=owner, entry=entry, parents=parents: entry_sources(owner, entry, parents),
            ):
                if not chosen or source.choice in chosen or not patches_removed(snapshot, source.option):
                    yield source
    yield from reviewed_sources(snapshot)


def patches_removed(snapshot: Snapshot, option: Record) -> bool:
    """Whether an option patches, without creating, an entry the world has removed.

    For an unchosen option of an answered decision that makes it inert: only the chosen option's sets apply."""
    sets = thaw_value(option.sets())
    if not isinstance(sets, dict):
        return False
    patched = [target for target, patch in sets.items() if isinstance(patch, dict) and "area" not in patch]
    absent = [target for target in patched if target not in snapshot.entries]
    if not absent:
        return False
    reserved = {collision_key(name) for name in snapshot.reserved_ids}
    return any(collision_key(target.partition("/")[2]) in reserved for target in absent)


def displaced_candidate(snapshot: Snapshot, answer: EffectiveAnswer) -> bool:
    """Keep unchanged displaced creations and retirements historical; rewritten candidates are checked."""
    displaced = {
        edge.target
        for current in reviewed_history(snapshot)
        if current.effective
        for edge in current.supersedes
        if edge.answer == answer.id and () in edge.fields
    }
    event = snapshot.history.events.get(answer.id)
    if event is None:
        return False
    for target in displaced:
        ref = event.child("after").value(target)
        if isinstance(ref, str):
            if event.child("before").value(target) is None:
                return True
            before = snapshot.history.resolve(target, ref, snapshot.entries)
            live = snapshot.entries.get(target)
            if retired_keys(target, before, record_data(live) if live is not None else None):
                return True
    return False


def entry_sources(owner: str, entry: Record, parents: list[OptionProjection]) -> tuple[OptionProjection, ...]:
    return tuple(
        OptionProjection(owner, option, reviewed=any(OptionProjection(owner, option).same_effect(parent) for parent in parents))
        for option in entry.options()
    )


def reviewed_sources(snapshot: Snapshot) -> Iterator[OptionProjection]:
    """Read surviving reviewed origins without mixing in hypothetical traversal sources."""
    for answer, (owner, option) in surviving_answers(snapshot):
        if option.sets() or not answer.option.sets():
            yield OptionProjection(owner, option, answer.id)


def answer_links(snapshot: Snapshot) -> Iterator[tuple[EffectiveAnswer, str, Link]]:
    """Every (answer, subject, link) its chosen option contributes: the references an effective answer leaves live."""
    for answer in effective_answers(snapshot):
        subject = f"{answer.decision}#options/{answer.option.text('id')}"
        for local, link in walked(
            snapshot, answer.option, "Option", answer.decision, subject, occurrence=("options", answer.option.text("id")), body=True
        ):
            yield answer, local, link


def prescribed_links(snapshot: Snapshot) -> Iterator[tuple[str, str, str, Link]]:
    """Every (decision, option id, subject, link) a surviving prescription leaves live."""
    for decision, option in prescribed_options(snapshot):
        for subject, link in walked(snapshot, option, "Option", decision, decision):
            yield decision, option.text("id"), subject, link


def live_decision_references(snapshot: Snapshot) -> Iterator[tuple[str, str, Link]]:
    """Answered decisions follow effective prescriptions; unanswered ones follow every option."""
    answers = effective_answers(snapshot)
    answered = {answer.decision for answer in answers}
    for address, entry in snapshot.entries.items():
        if entry.text("kind") != "decision":
            continue
        for subject, link in walked(snapshot, entry, "decision", address, address, body=address in answered):
            yield address, subject, link
    for answer, local, link in answer_links(snapshot):
        yield answer.decision, local, link
    for decision, _option, subject, link in prescribed_links(snapshot):
        yield decision, subject, link


def incompatible(left: Prescription, right: Prescription) -> bool:
    if left.target != right.target or assignment_origin(left) == assignment_origin(right):
        return False
    if left.path == right.path:
        return not same_literal(left.value, right.value)
    parent, child = sorted((left, right), key=lambda item: len(item.path))
    return child.path[: len(parent.path)] == parent.path and not isinstance(parent.value, dict) and child.value is not None


def assignment_origin(item: Prescription) -> tuple[str, ...]:
    return ("answer", item.answer)


def assignment_occurrence(left: Prescription, right: Prescription, path: tuple[str, ...]) -> tuple[str | int, ...]:
    return "assignments", *sorted((left.answer, right.answer)), *path


def check_assignments(snapshot: Snapshot) -> list[Finding]:
    answers = effective_answers(snapshot)
    findings = []
    for cycle in sorted(projection(snapshot).cycles, key=sorted):
        decisions = tuple(sorted({answer.decision for answer in answers if answer.id in cycle}))
        findings.append(
            Finding(
                Rule.SUPERSESSION_CYCLE,
                decisions[0],
                "cyclic supersession; retain prescriptions and ask the owner to resolve precedence",
                addresses=decisions,
                field_path="supersedes",
                obligation="supersession-cycle",
                occurrence=("supersession", *sorted(cycle)),
                snapshot=snapshot.context,
            )
        )
    fields = prescriptions(snapshot)
    for item in proposed_prescriptions(snapshot) if snapshot.selection_origins else ():
        if not any(
            (assignment_origin(item), item.target, item.path) == (assignment_origin(old), old.target, old.path)
            and same_literal(item.value, old.value)
            for old in fields
        ):
            fields.append(item)
    for left, right in combinations(fields, 2):
        if not incompatible(left, right):
            continue
        decisions = tuple(sorted((left.decision, right.decision)))
        path = min((left.path, right.path), key=len)
        findings.append(
            Finding(
                Rule.ASSIGNMENT_CONFLICT,
                left.target,
                f"incompatible effective prescriptions from {decisions[0]} and {decisions[1]}; name explicit supersession",
                addresses=decisions,
                field_path=".".join(path),
                occurrence=assignment_occurrence(left, right, path),
                snapshot=snapshot.context,
            )
        )
    return findings
