"""Deterministic, immutable review displays over the effective history projection."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import TYPE_CHECKING

from ogy.v3.assignments import effective_answers, effective_snapshot, pending_answers, prescribed_options
from ogy.v3.candidates import option_snapshot
from ogy.v3.field_fills import FieldFill, bind_fills, validate_fills
from ogy.v3.fingerprints import fingerprint
from ogy.v3.model import Record, literal_data, parse_fields, shape_error, validate
from ogy.v3.records import record_data, thaw_value
from ogy.v3.schema import COMMON, KINDS, SHAPES
from ogy.v3.values import Unresolved, Value, binding_marker, is_missing, same_literal

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from ogy.v3.snapshot import Snapshot


def literal(value: Value) -> str:
    if is_missing(value):
        return "absent"
    return json.dumps(literal_data(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"))


@dataclass(frozen=True)
class ReviewCard:
    """One already rendered card; later candidate mutations cannot change its display."""

    identity: str
    lines: tuple[str, ...]


@dataclass(frozen=True)
class ReviewDisplay:
    """The exact ordered display to fingerprint and re-render under the answer writer lock."""

    header: str
    cards: tuple[ReviewCard, ...]

    def render(self) -> str:
        return self.header + "".join(f"{index}. " + "\n".join(card.lines) + "\n" for index, card in enumerate(self.cards, 1))

    @property
    def fingerprint(self) -> str:
        return fingerprint(self.render())


@dataclass(frozen=True)
class Effect:
    target: str
    path: tuple[str, ...]
    before: str
    after: str

    def line(self) -> str:
        location = self.target + ("." + ".".join(self.path) if self.path else "")
        return f"{location}: {self.before} -> {self.after}"


def field_value(snapshot: Snapshot, target: str, path: tuple[str, ...]) -> Value:
    entry = snapshot.entries.get(target)
    value: Value = record_data(entry) if entry else Unresolved.MISSING
    for key in path:
        value = value.get(key, Unresolved.MISSING) if isinstance(value, dict) else Unresolved.MISSING
    return value


def patch_fields(value: Value, shape: str, path: tuple[str, ...] = ()) -> Iterator[tuple[tuple[str, ...], Value, str]]:
    """Flatten sparse mappings only; ordered lists and authored literals remain whole."""
    if not isinstance(value, dict) or not value or binding_marker(value):
        yield path, value, shape
        return
    fields = {**COMMON, **SHAPES.get(shape, {})} if shape in KINDS else SHAPES.get(shape, {})
    for key, item in sorted(value.items()):
        form = fields.get(key, "value")
        if isinstance(item, dict) and form.startswith("map:") and not binding_marker(item):
            for name, child in sorted(item.items()):
                yield from patch_fields(child, form[4:], (*path, key, name))
        else:
            yield from patch_fields(item, form, (*path, key))


def option_effects(snapshot: Snapshot, option: Record) -> tuple[Effect, ...]:
    effects = []
    sets = thaw_value(option.sets())
    projected = option_snapshot(snapshot, option)
    for target, patch in sorted(sets.items()) if isinstance(sets, dict) and not binding_marker(sets) else ():
        for path, value, form in patch_fields(patch, target.partition("/")[0]):
            marker = binding_marker(value)
            after = (
                f"fill {marker.name} <{form}>"
                if marker
                else "remove field"
                if path and value is None
                else "remove entry"
                if value is None
                else literal(value)
            )
            hints = tuple(fill_hints(value, form)) if not marker else ()
            if isinstance(value, dict) and not value:
                after = literal(field_value(projected, target, path))
            if hints:
                after += " (" + ", ".join(hints) + ")"
            effects.append(Effect(target, path, literal(field_value(snapshot, target, path)), after))
    return tuple(effects)


def bind_options(entry: Record, supplied: dict[str, Value]) -> tuple[Record, ...]:
    used: set[str] = set()
    options = []
    for option in entry.options():
        filled: list[FieldFill] = []
        data = bind_fills(record_data(option), "Option", supplied, used, filled)
        validate_fills(data, filled)
        parsed = parse_fields(data, "Option")
        validate(parsed, "Option")
        options.append(Record(parsed, readonly=True))
    if used != supplied.keys():
        shape_error("fills contain unused names", "fills")
    return tuple(options)


def fill_hints(value: Value, form: str) -> Iterator[str]:
    marker = binding_marker(value)
    if marker:
        yield f"fill {marker.name} <{form}>"
    elif isinstance(value, list) and form.startswith("list:"):
        for child in value:
            yield from fill_hints(child, form[5:])
    elif isinstance(value, dict):
        fields = {**COMMON, **SHAPES.get(form, {})} if form in KINDS else SHAPES.get(form, {})
        for key, child in sorted(value.items()):
            nested = key.partition("/")[0] if form == "patches" else form[4:] if form.startswith("map:") else fields.get(key, "value")
            yield from fill_hints(child, nested)


def call_lines(snapshot: Snapshot, targets: set[str]) -> tuple[str, ...]:
    lines = []
    for address, entry in sorted(snapshot.entries.items()):
        if entry.text("kind") != "flow":
            continue
        for step in entry.records("steps"):
            subject = f"{address}#steps/{step.text('id')}"
            if address not in targets and subject not in targets:
                continue
            callee = step.text("to")
            if not callee and step.text("mode") != "call":
                continue
            recipient = callee or literal(step.value("to"))
            lines.append(f"{subject}: call -> {recipient}; waits={literal(step.value('waits'))}")
            lines.append("Call or transfer? call")
            lines.extend(
                f"{'Handling' if outcome.strings('covers') or outcome.has('after') else 'Immediate'}: "
                f"{address}#outcomes/{step.text('id')}/{outcome.text('id')} -> {literal(outcome.value('to'))}"
                + (f"; writes={literal(outcome.value('writes'))}" if outcome.has("writes") else "")
                for outcome in step.records("outcomes")
            )
            results = sorted(snapshot.completions(callee))
            lines.extend(f"Eventual: {result} -> {literal(snapshot.subjects[result].value('to'))}" for result in results)
            if not results:
                lines.append("Eventual: unknown (recipient alone does not declare a result)")
        # A destination flow transfers responsibility; a Step.to invokes a call.
        for step in entry.records("steps"):
            subject = f"{address}#steps/{step.text('id')}"
            if address not in targets and subject not in targets:
                continue
            for outcome in step.records("outcomes"):
                transfer = outcome.child("to").text("flow")
                if transfer:
                    lines.append(f"{subject}/{outcome.text('id')}: transfer -> {transfer}")
                    lines.append("Call or transfer? transfer")
    return tuple(lines)


def relevant_targets(entry: Record, options: tuple[Record, ...]) -> set[str]:
    targets = set(entry.strings("applies_to")) | set(entry.strings("uses"))
    for option in options:
        effects = thaw_value(option.sets())
        if isinstance(effects, dict) and not binding_marker(effects):
            targets.update(effects)
        targets.update(acceptance.text("call") for acceptance in option.records("accepts"))
    return targets


def result_targets(snapshot: Snapshot, targets: set[str]) -> set[str]:
    """A result's reviewed meaning is its complete Outcome, not only its destination."""
    return {
        result
        for flow in snapshot.flows()
        for step in flow.records("steps")
        if flow.address in targets or f"{flow.address}#steps/{step.text('id')}" in targets
        for result in snapshot.completions(step.text("to"))
    }


def answer_lines(snapshot: Snapshot, address: str) -> list[str]:
    lines = ["  Current effective answers:"]
    surviving = list(prescribed_options(snapshot))
    for answer, (_, option) in zip(effective_answers(snapshot), surviving, strict=True):
        if answer.decision == address:
            data = {**record_data(answer.option), "sets": thaw_value(option.sets())}
            if not data["sets"]:
                data.pop("sets")
            lines.append(f"    {answer.id}: {literal(data)}")
    if len(lines) == 1:
        lines[0] += " none"
    pending = [answer for answer in pending_answers(snapshot) if answer.decision == address]
    lines.append("  Pending answers:" + ("" if pending else " none"))
    lines.extend(f"    {answer.id}: {literal(record_data(answer.option))}" for answer in pending)
    return lines


def metadata(option: Record) -> dict[str, Value]:
    return {key: value for key, value in record_data(option).items() if key not in {"id", "label", "sets"}}


def option_lines(active: Snapshot, options: tuple[Record, ...], targets: set[str], calls: tuple[str, ...]) -> list[str]:
    effects = [option_effects(active, option) for option in options]
    common = tuple(effect for effect in effects[0] if all(effect in branch for branch in effects[1:])) if effects else ()
    shared = (
        {
            key: value
            for key, value in metadata(options[0]).items()
            if all(key in metadata(option) and same_literal(value, metadata(option)[key]) for option in options[1:])
        }
        if options
        else {}
    )
    lines = ["  Common effects:" + ("" if common or shared else " none")]
    lines.extend(f"    {effect.line()}" for effect in common)
    lines.extend(f"    {key}: {literal(value)}" for key, value in sorted(shared.items()))
    for option, branch in zip(options, effects, strict=True):
        lines.append(f"  Option {option.text('id')}: {option.text('label')}")
        additional = [effect for effect in branch if effect not in common]
        lines.extend(f"    {effect.line()}" for effect in additional)
        extra = {key: value for key, value in metadata(option).items() if key not in shared}
        lines.extend(f"    {key}: {literal(value)}" for key, value in sorted(extra.items()))
        sets = thaw_value(option.sets())
        unresolved = not isinstance(sets, dict) or binding_marker(sets) is not None
        if unresolved:
            lines.append(f"    Unresolved sets: {literal(sets)}")
        elif not additional and not extra:
            lines.append("    Additional effects: none")
        projected = call_lines(option_snapshot(active, option), targets)
        if projected != calls:
            lines.append("    Calls after choice:")
            lines.extend(f"      {line}" for line in projected)
            if not projected:
                lines.append("      none")
    if not options:
        lines.append("  Options: none")
    return lines


def review_cards(
    snapshot: Snapshot,
    addresses: Sequence[str],
    *,
    fills: dict[str, dict[str, Value]] | None = None,
) -> ReviewDisplay:
    """Render precisely this ordered selection without writing receipts, answers or policy."""
    supplied = fills or {}
    if len(set(addresses)) != len(addresses) or set(supplied) - set(addresses):
        message = "review selection contains duplicate cards or fills for unselected cards"
        raise ValueError(message)
    active = effective_snapshot(snapshot)
    cards = []
    for address in addresses:
        entry = snapshot.entries.get(address)
        if entry is None or entry.text("kind") != "decision":
            message = f"review card is not a live decision: {address}"
            raise ValueError(message)
        options = bind_options(entry, supplied.get(address, {}))
        targets = relevant_targets(entry, options)
        # Reviewed prescriptions may name targets no longer present in candidate alternatives.
        for owner, option in prescribed_options(snapshot):
            if owner == address:
                effects = thaw_value(option.sets())
                if isinstance(effects, dict):
                    targets.update(effects)
        results = result_targets(active, targets)
        for option in options:
            results.update(result_targets(option_snapshot(active, option), targets))
        targets.update(results)
        details = {key: value for key, value in entry.data.items() if key not in {"id", "kind", "says", "proposal"}}
        lines = [f"{address}: {entry.text('says')}", f"  Question details: {literal(details)}", *answer_lines(snapshot, address)]
        lines.append(f"  Proposal: {literal(entry.value('proposal'))}")
        lines.append("  Targets (effective baseline; omitted fields stay unchanged):" + ("" if targets else " none"))
        for target in sorted(targets):
            content = active.subjects.get(target)
            lines.append(f"    {target}: {literal(record_data(content) if content else Unresolved.MISSING)}")
        calls = call_lines(active, targets)
        if calls:
            lines.append("  Calls now:")
            lines.extend(f"    {line}" for line in calls)
        lines.extend(option_lines(active, options, targets, calls))
        cards.append(ReviewCard(address, tuple(lines)))
    header = snapshot.context.header() + f"constitution: {snapshot.context.constitution}\n"
    return ReviewDisplay(header, tuple(cards))
