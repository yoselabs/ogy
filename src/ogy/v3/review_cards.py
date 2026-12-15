"""Deterministic, immutable review displays over the effective history projection."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ogy.v3.assignments import effective_answers, effective_snapshot, pending_answers, prescribed_options
from ogy.v3.authority import authority
from ogy.v3.candidates import option_snapshot
from ogy.v3.field_fills import bind_options
from ogy.v3.fingerprints import fingerprint
from ogy.v3.inspections import binding_value
from ogy.v3.model import Record
from ogy.v3.readiness import exact
from ogy.v3.receipt_records import area_member_lines
from ogy.v3.records import record_data, thaw_value
from ogy.v3.review_baselines import baseline_lines, call_lines
from ogy.v3.review_dependencies import question_targets
from ogy.v3.review_display import ReviewCard, ReviewDisplay
from ogy.v3.review_history import recorded_choices, review_changes, reviewed_inputs
from ogy.v3.review_metadata import metadata_lines
from ogy.v3.schema import COMMON, KINDS, SHAPES
from ogy.v3.values import Unresolved, Value, binding_marker, is_missing, same_literal

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from ogy.v3.snapshot import Snapshot


@dataclass(frozen=True)
class Effect:
    target: str
    path: tuple[str, ...]
    before: str
    after: str

    def line(self) -> str:
        location = self.target + ("." + ".".join(self.path) if self.path else "")
        if self.before == self.after:
            return f"{location}: unchanged {self.before}"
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
        if isinstance(item, dict) and item and form.startswith("map:") and not binding_marker(item):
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
                else exact(value)
            )
            hints = tuple(fill_hints(value, form)) if not marker else ()
            if isinstance(value, dict) and not value:
                after = exact(field_value(projected, target, path))
            if hints:
                after += " (" + ", ".join(hints) + ")"
            effects.append(Effect(target, path, exact(field_value(snapshot, target, path)), after))
    return tuple(effects)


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


def answer_lines(snapshot: Snapshot, address: str) -> list[str]:
    lines = ["  Current effective answers:"]
    surviving = list(prescribed_options(snapshot))
    paired = sorted(zip(effective_answers(snapshot), surviving, strict=True), key=lambda pair: pair[0].id)
    for answer, (_, option) in paired:
        if answer.decision == address:
            data = {**record_data(answer.option), "sets": thaw_value(option.sets())}
            if not data["sets"]:
                data.pop("sets")
            lines.append(f"    {answer.id}: {exact({key: value for key, value in data.items() if key != 'accepts'})}")
            lines.extend(metadata_lines({"accepts": data["accepts"]}, "      ") if "accepts" in data else [])
            lines.extend(interaction_lines(snapshot, answer.id))
    if len(lines) == 1:
        lines[0] += " none"
    pending = [answer for answer in pending_answers(snapshot) if answer.decision == address]
    lines.append("  Pending answers:" + ("" if pending else " none"))
    for answer in pending:
        data = record_data(answer.option)
        lines.append(f"    {answer.id}: {exact({key: value for key, value in data.items() if key != 'accepts'})}")
        lines.extend(metadata_lines({"accepts": data["accepts"]}, "      ") if "accepts" in data else [])
        lines.extend(interaction_lines(snapshot, answer.id))
    current = {answer.id for answer in (*effective_answers(snapshot), *pending)}
    for value in recorded_choices(snapshot, (address,)):
        if isinstance(value, dict) and value.get("id") not in current:
            record = Record(value)
            option = record.child("option")
            content = {key: item for key, item in option.data.items() if key != "accepts"}
            lines.append(f"  Earlier recorded choice {record.text('id')}: {exact(content)}")
            lines.extend(metadata_lines({"sets": thaw_value(option.sets())}, "    ") if option.has("sets") else [])
            lines.extend(metadata_lines({"accepts": option.value("accepts")}, "    ") if option.has("accepts") else [])
            lines.extend(interaction_lines(snapshot, record.text("id")))
    return lines


def interaction_lines(snapshot: Snapshot, identity: str) -> list[str]:
    event = snapshot.history.events.get(identity)
    if event is None:
        return []
    metadata = {key: value for key, value in event.data.items() if key not in {"before", "after", "receipt"}}
    return [
        "      Recorded interaction:",
        *metadata_lines(metadata, "        "),
        f"      Receipt fingerprint: {event.child('receipt').text('meaning')}",
    ]


def metadata(option: Record) -> dict[str, Value]:
    return {key: value for key, value in record_data(option).items() if key not in {"id", "label", "sets"}}


def card_authority(snapshot: Snapshot, identity: str) -> Record:
    return authority(
        identity,
        area=snapshot.entries[identity].text("area"),
        live=True,
        answers=effective_answers(snapshot),
        events=snapshot.history.events,
        entries=snapshot.entries,
        unchanged_inputs=reviewed_inputs(snapshot),
    )


def grant_members(snapshot: Snapshot, options: tuple[Record, ...]) -> Record:
    """Compute every alternative's area boundary once for display and answer retention."""
    members: dict[str, Value] = {}
    for option in options:
        areas: dict[str, Value] = {}
        for target in sorted(set(option.child("delegates").strings("targets"))):
            if target.startswith("area/"):
                areas[target] = [
                    identity
                    for identity, member in sorted(snapshot.entries.items())
                    if member.text("kind") == "decision" and member.text("area") == target.removeprefix("area/")
                ]
        if areas:
            members[option.text("id")] = areas
    return Record(members, readonly=True)


def option_lines(active: Snapshot, options: tuple[Record, ...], targets: set[str], calls: tuple[str, ...], proposal: Value) -> list[str]:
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
    lines.extend(metadata_lines(shared, "    "))
    proposed = Record(proposal).text("chose") if isinstance(proposal, dict) else ""
    for option, branch in zip(options, effects, strict=True):
        marker = " [proposed]" if proposed == option.text("id") else ""
        lines.append(f"  Option {option.text('id')}: {exact(option.value('label'))}{marker}")
        if marker:
            lines.append(f"    Proposal: {exact(proposal)}")
        content = {key: value for key, value in record_data(option).items() if key != "accepts"}
        lines.append(f"    Reviewed option: {exact(content)}")
        additional = [effect for effect in branch if effect not in common]
        lines.extend(f"    {effect.line()}" for effect in additional)
        extra = {key: value for key, value in metadata(option).items() if key not in shared}
        lines.extend(metadata_lines(extra, "    "))
        sets = thaw_value(option.sets())
        unresolved = not isinstance(sets, dict) or binding_marker(sets) is not None
        if unresolved:
            lines.append(f"    Unresolved sets: {exact(sets)}")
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
    if not is_missing(proposal) and not any(option.text("id") == proposed for option in options):
        lines.append(f"  Unmatched proposal: {exact(proposal)}")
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
        targets = question_targets(active, entry, options)
        details = {key: value for key, value in entry.data.items() if key not in {"id", "kind", "says", "proposal"}}
        lines = [f"{address}: {exact(entry.value('says'))}"]
        changes = review_changes(snapshot, address)
        if changes and any(answer.decision == address for answer in effective_answers(snapshot)):
            lines.append("  Reopened:")
            lines.extend(f"    {exact(change)}" for change in changes)
        calls = call_lines(active, targets)
        lines.extend(option_lines(active, options, targets, calls, entry.value("proposal")))
        members = grant_members(active, options)
        lines.extend(area_member_lines(members))
        lines.append(f"  Question details: {exact(details)}")
        lines.extend(answer_lines(snapshot, address))
        authority = card_authority(snapshot, address)
        lines.append(f"  Authority: {exact(authority.data)}")
        lines.extend(baseline_lines(active, targets))
        baselines = []
        for target in sorted(targets):
            value = binding_value(active, target)
            baselines.append((target, None if is_missing(value) else fingerprint(value)))
        effects = tuple((f"{address}#{option.text('id')}", fingerprint(record_data(option))) for option in options)
        cards.append(ReviewCard(address, tuple(lines), tuple(baselines), effects, authority, members))
    header = (
        snapshot.context.header()
        + f"constitution: {snapshot.context.constitution}\nLocal trust: history does not authenticate the speaker.\n"
    )
    history_backed = snapshot.answers is None and not snapshot.approval_claims and not snapshot.hypothetical and not snapshot.errors
    return ReviewDisplay(header, tuple(cards), history_backed)
