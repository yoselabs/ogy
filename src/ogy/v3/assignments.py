"""Compare effective sparse field prescriptions without inferring policy precedence."""

from __future__ import annotations

from dataclasses import replace
from itertools import combinations
from typing import TYPE_CHECKING

from ogy.v3.candidates import (
    OptionProjection,
    candidate_options,
    decision_body,
    hypothetical_selection,
    option_snapshot,
    reviewed_history,
    selected_options,
)
from ogy.v3.directed_graph import cyclic_components
from ogy.v3.links import Finding, walk
from ogy.v3.model import (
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
from ogy.v3.records import record_data, thaw_value
from ogy.v3.rules import Rule

if TYPE_CHECKING:
    from collections.abc import Iterator

    from ogy.v3.links import Link
    from ogy.v3.snapshot import Snapshot


def build_effective_view(snapshot: Snapshot) -> EffectiveView:
    """Own answer selection, supersession and surviving option reconstruction."""
    answers = read_answers(reviewed_history(snapshot), snapshot.entries)
    cycles = supersession_cycles(answers)
    fields = surviving_prescriptions(answers, cycles)
    return EffectiveView(answers, frozenset(cycles), tuple(fields), tuple(reconstruct_options(answers, fields)))


def projection(snapshot: Snapshot) -> EffectiveView:
    """Memoize the view until its answer source changes; replacements start uncached."""
    inline = (
        tuple(
            (address, ordered_source(record_data(entry))) for address, entry in snapshot.entries.items() if entry.text("kind") == "decision"
        )
        if snapshot.answers is None and snapshot.reviewed_answers is None
        else ()
    )
    source = snapshot.reviewed_answers if snapshot.reviewed_answers is not None else snapshot.answers
    if snapshot.effective_view is None or source is not snapshot.answer_source or inline != snapshot.inline_source:
        snapshot.effective_view = build_effective_view(snapshot)
        snapshot.answer_source = source
        snapshot.inline_source = inline
    return snapshot.effective_view


def ordered_source(value: Value) -> tuple[object, ...]:
    """Preserve traversal order and literal types in the projection's input key."""
    if isinstance(value, dict):
        return (dict, tuple((key, ordered_source(child)) for key, child in value.items()))
    if isinstance(value, list):
        return (list, tuple(ordered_source(child) for child in value))
    if isinstance(value, float):
        # Match literal identity, including signed zero and reflexive nonfinite values.
        return (float, float.hex(value))
    return (type(value), value)


def effective_content(snapshot: Snapshot, address: str) -> Value:
    """Bind decision meaning to surviving prescriptions, never mutable candidate choices."""
    entry = snapshot.subjects.get(address)
    if entry is None:
        return Unresolved.MISSING
    if entry.text("kind") != "decision":
        return entry.data
    return {
        **{key: value for key, value in entry.data.items() if key not in {"options", "answer", "proposal"}},
        "effective": [
            {"answer": item.answer, "target": item.target, "path": list(item.path), "value": item.value}
            for item in prescriptions(snapshot)
            if item.decision == address
        ],
    }


def effective_answers(snapshot: Snapshot) -> tuple[EffectiveAnswer, ...]:
    return projection(snapshot).answers


def prescribed_fields(value: Value, path: tuple[str, ...] = ()) -> Iterator[tuple[tuple[str, ...], Value]]:
    if isinstance(value, dict):
        # A mapping requires an object, but says nothing about unmentioned members.
        yield path, {}
        for key, child in value.items():
            yield from prescribed_fields(child, (*path, key))
    else:
        yield path, value


def supersession_cycles(answers: tuple[EffectiveAnswer, ...]) -> set[frozenset[str]]:
    duplicates = duplicate_answer_ids(answers)
    if duplicates:
        message = f"duplicate answer id {', '.join(duplicates)}"
        raise ValueError(message)
    edges = {answer.id: {item.answer for item in answer.supersedes if item.fields} for answer in answers}
    return cyclic_components(edges)


def prescriptions(snapshot: Snapshot) -> list[Prescription]:
    return list(projection(snapshot).prescriptions)


class HypotheticalPrescription(Prescription):
    """An option-origin comparison, structurally distinct from every reviewed answer id."""


def applicable_answer(snapshot: Snapshot, owner: str, answers: list[EffectiveAnswer]) -> str | None:
    original = snapshot.selection_origins.get(owner)
    before = selected_options(original) if original else []
    applicable = [
        answer for answer in answers if before and OptionProjection(owner, before[0]).same_effect(OptionProjection(owner, answer.option))
    ]
    return applicable[0].id if len(applicable) == 1 else answers[0].id if len(answers) == 1 else None


def changed_selections(snapshot: Snapshot) -> Iterator[OptionProjection]:
    """Keep actual hypothetical selections separate from reviewed history and unchanged echoes."""
    answers = effective_answers(snapshot)
    for owner in snapshot.selection_origins:
        option = hypothetical_selection(snapshot, owner)
        if option is not None:
            item = OptionProjection(owner, option, (owner, option.text("id")))
            if not any(answer.decision == owner and item.same_effect(OptionProjection(owner, answer.option)) for answer in answers):
                yield item


def proposed_prescriptions(snapshot: Snapshot, *, include_withdrawn: bool = False) -> list[Prescription]:
    """Combine edits and selections; optionally retain withdrawn effects for conflict checks."""
    answers = effective_answers(snapshot)
    if not snapshot.selection_origins:
        return prescriptions(snapshot)
    selections = {item.owner: item.option for item in changed_selections(snapshot)}
    proposed = []
    for answer in answers:
        if answer.decision not in snapshot.selection_origins:
            proposed.append(answer)
            continue
        entry = snapshot.entries.get(answer.decision)
        if entry is None:
            continue
        original = snapshot.selection_origins[answer.decision]
        before = [option for option in candidate_options(original) if option.text("id") == answer.option.text("id")] if original else []
        options = [option for option in candidate_options(entry) if option.text("id") == answer.option.text("id")]
        siblings = [item for item in answers if item.decision == answer.decision]
        rewritten = len(before) == len(options) == 1 and not OptionProjection(answer.decision, before[0]).same_effect(
            OptionProjection(answer.decision, options[0])
        )
        mirror = selected_options(original) if original else []
        withdrawn = (
            mirror
            and not entry.has("answer")
            and applicable_answer(snapshot, answer.decision, siblings) == answer.id
            and OptionProjection(answer.decision, mirror[0]).same_effect(OptionProjection(answer.decision, answer.option))
        )
        if withdrawn and not include_withdrawn:
            continue
        comparison_options = [options[0]] if rewritten else []
        selection = selections.get(answer.decision)
        if (
            selection is not None
            and applicable_answer(snapshot, answer.decision, siblings) == answer.id
            and (
                not comparison_options
                or not OptionProjection(answer.decision, selection).same_effect(OptionProjection(answer.decision, comparison_options[0]))
            )
        ):
            comparison_options = [*comparison_options, selection] if include_withdrawn else [selection]
        proposed.extend(replace(answer, option=option) for option in comparison_options or [answer.option])
    fields = surviving_prescriptions(tuple(proposed), set(projection(snapshot).cycles))
    fields.extend(
        HypotheticalPrescription(option.text("id"), owner, target, path, value)
        for owner, option in selections.items()
        if applicable_answer(snapshot, owner, [answer for answer in answers if answer.decision == owner]) is None
        for effects in (thaw_value(option.sets()),)
        if isinstance(effects, dict)
        for target, patch in effects.items()
        for path, value in prescribed_fields(patch)
    )
    return fields


def surviving_prescriptions(answers: tuple[EffectiveAnswer, ...], cycles: set[frozenset[str]]) -> list[Prescription]:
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
        if not any(old == answer.id and address == target and path[: len(field)] == field for old, address, field in displaced)
    ]


def effective_snapshot(snapshot: Snapshot) -> Snapshot:
    """Apply the full surviving prescription view through the shared option projection."""
    for _, option in prescribed_options(snapshot):
        snapshot = option_snapshot(snapshot, option)
    return snapshot


def prescribed_options(snapshot: Snapshot) -> Iterator[tuple[str, Record]]:
    """Reconstruct only surviving fields for the schema-typed reference walker."""
    yield from projection(snapshot).options


def reconstruct_options(answers: tuple[EffectiveAnswer, ...], fields: list[Prescription]) -> Iterator[tuple[str, Record]]:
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
    for (answer, decision), targets in patches.items():
        yield decision, Record({"id": options[answer].text("id"), "sets": targets}, readonly=True)


def projection_sources(snapshot: Snapshot) -> Iterator[OptionProjection]:
    """One source list for checks and inspection, preserving candidate and prescription origins."""
    answers = effective_answers(snapshot)
    reviewed: dict[tuple[str, str], list[OptionProjection]] = {}
    for answer in answers:
        reviewed.setdefault((answer.decision, answer.option.text("id")), []).append(OptionProjection(answer.decision, answer.option))
    for owner, entry in snapshot.entries.items():
        if entry.text("kind") == "decision":
            for option in candidate_options(entry):
                item = OptionProjection(owner, option)
                parents = reviewed.get(item.choice, [])
                yield OptionProjection(owner, option, reviewed=any(item.same_effect(parent) for parent in parents))
    yield from reviewed_sources(snapshot)
    yield from changed_selections(snapshot)


def reviewed_sources(snapshot: Snapshot) -> Iterator[OptionProjection]:
    """Read surviving reviewed origins without mixing in hypothetical traversal sources."""
    for answer, (owner, option) in zip(effective_answers(snapshot), prescribed_options(snapshot), strict=True):
        if option.sets() or not answer.option.sets():
            yield OptionProjection(owner, option, answer.id)


def live_decision_references(snapshot: Snapshot) -> Iterator[tuple[str, str, Link]]:
    """Answered decisions follow effective prescriptions; unanswered ones follow every option."""
    answers = effective_answers(snapshot)
    answered = {answer.decision for answer in answers}
    for address, entry in snapshot.entries.items():
        if entry.text("kind") != "decision":
            continue
        active = decision_body(entry) if address in answered or entry.has("answer") else entry
        for subject, link in walk(active, "decision", address, address):
            yield address, subject, link
    for answer in answers:
        active = Record({key: value for key, value in answer.option.data.items() if key != "sets"})
        subject = f"{answer.decision}#options/{answer.option.text('id')}"
        for local, link in walk(active, "Option", answer.decision, subject, occurrence=("options", answer.option.text("id"))):
            yield answer.decision, local, link
    for decision, option in prescribed_options(snapshot):
        for subject, link in walk(option, "Option", decision, decision):
            yield decision, subject, link


def incompatible(left: Prescription, right: Prescription) -> bool:
    if left.target != right.target or assignment_origin(left) == assignment_origin(right):
        return False
    if left.path == right.path:
        return not same_literal(left.value, right.value)
    parent, child = sorted((left, right), key=lambda item: len(item.path))
    return child.path[: len(parent.path)] == parent.path and not isinstance(parent.value, dict) and child.value is not None


def assignment_origin(item: Prescription) -> tuple[str, ...]:
    return ("option", item.decision, item.answer) if isinstance(item, HypotheticalPrescription) else ("answer", item.answer)


def assignment_occurrence(left: Prescription, right: Prescription, path: tuple[str, ...]) -> tuple[str | int, ...]:
    if not isinstance(left, HypotheticalPrescription) and not isinstance(right, HypotheticalPrescription):
        return "assignments", *sorted((left.answer, right.answer)), *path
    first, second = sorted((assignment_origin(left), assignment_origin(right)))
    return "assignments", len(first), *first, len(second), *second, *path


def check_selections(snapshot: Snapshot) -> list[Finding]:
    reviewed = list(reviewed_sources(snapshot))
    choices = {item.choice for item in reviewed}
    # Only a continuously retained original mirror is exempt from non-surviving history.
    displaced = {
        (answer.decision, answer.option.text("id"))
        for answer in reviewed_history(snapshot)
        if (original := snapshot.selection_origins.get(answer.decision, snapshot.entries.get(answer.decision))) is not None
        and not original.flag("mirror_withdrawn")
        and original.answer().text("chose") == answer.option.text("id")
        and snapshot.entries.get(answer.decision, Record({})).answer().text("chose") == answer.option.text("id")
    } - choices
    selections = {
        (address, entry.answer().text("chose"))
        for address, entry in snapshot.entries.items()
        if entry.text("kind") == "decision" and entry.has("answer")
        if (address, entry.answer().text("chose")) not in displaced
    }
    for item in reviewed:
        chose = snapshot.entries.get(item.owner, Record({})).answer().text("chose")
        original = snapshot.selection_origins.get(item.owner)
        before = selected_options(original) if original is not None else []
        # A withdrawn inactive mirror no longer owns a later rename.
        if original and original.flag("mirror_withdrawn") and (item.owner, original.answer().text("chose")) not in choices:
            before.clear()
        mirror = before[0].text("id") if before else chose
        # A projected rename belongs to its original mirror, or the sole reviewed selection.
        owns_mirror = item.option.text("id") == mirror or (
            not before and len({selection for owner, selection in choices if owner == item.owner}) == 1
        )
        selections.add((item.owner, chose if owns_mirror and chose and (item.owner, chose) not in displaced else item.option.text("id")))
    return [
        Finding(
            Rule.ANSWER_OPTION,
            address,
            f"answer picks missing option {chose}",
            field_path="answer.chose",
            occurrence=("answer", "chose", chose),
            snapshot=snapshot.context,
        )
        for address, chose in sorted(selections)
        if not snapshot.entries.get(address, Record({})).patched(Record({"answer": {"chose": chose}})).selected()
    ]


def check_assignments(snapshot: Snapshot) -> list[Finding]:
    answers = effective_answers(snapshot)
    findings = check_selections(snapshot)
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
    for item in proposed_prescriptions(snapshot, include_withdrawn=True) if snapshot.selection_origins else ():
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
