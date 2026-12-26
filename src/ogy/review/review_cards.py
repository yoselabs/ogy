"""Deterministic, immutable review displays over the effective history projection."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from ogy.check.readiness import exact
from ogy.effective.agreement import agreement_line
from ogy.effective.assignments import effective_answers, effective_snapshot, pending_answers, surviving_answers
from ogy.effective.candidates import option_snapshot
from ogy.effective.postponement import postponed_words
from ogy.entries.field_fills import bind_options
from ogy.entries.fingerprints import fingerprint
from ogy.entries.forks import fork_lines, implicated
from ogy.entries.model import Record
from ogy.entries.records import record_data, thaw_value
from ogy.entries.schema import fields_of
from ogy.entries.values import Unresolved, Value, at, binding_marker, is_missing, same_literal
from ogy.events.authority import authority
from ogy.events.receipt_records import area_member_lines
from ogy.events.speaker import display_name
from ogy.review.inspections import binding_value
from ogy.review.review_baselines import baseline_lines, call_lines
from ogy.review.review_dependencies import question_targets
from ogy.review.review_display import ReviewCard, ReviewDisplay
from ogy.review.review_history import recorded_choices, review_changes, reviewed_inputs
from ogy.review.review_metadata import metadata_lines
from ogy.review.transitions import answer_transition

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from ogy.storage.snapshot import Snapshot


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
    return at(value, path)


def patch_fields(value: Value, shape: str, path: tuple[str, ...] = ()) -> Iterator[tuple[tuple[str, ...], Value, str]]:
    """Flatten sparse mappings only; ordered lists and authored literals remain whole."""
    if not isinstance(value, dict) or not value or binding_marker(value):
        yield path, value, shape
        return
    fields = fields_of(shape, strict=False)
    for key, item in sorted(value.items()):
        form = fields.get(key, "value")
        if isinstance(item, dict) and item and form.startswith("map:") and not binding_marker(item):
            for name, child in sorted(item.items()):
                yield from patch_fields(child, form[4:], (*path, key, name))
        else:
            yield from patch_fields(item, form, (*path, key))


def option_effects(snapshot: Snapshot, option: Record, projected: Snapshot) -> tuple[Effect, ...]:
    effects = []
    sets = thaw_value(option.sets())
    for target, patch in sorted(sets.items()) if isinstance(sets, dict) and not binding_marker(sets) else ():
        for path, value, form in patch_fields(patch, target.partition("/")[0]):
            marker = binding_marker(value)
            hints = tuple(fill_hints(value, form)) if not marker else ()
            after = (
                f"fill {marker.name} <{form}>"
                if marker
                else "remove field"
                if path and value is None
                else "remove entry"
                if value is None
                else exact(value if hints else field_value(projected, target, path))
            )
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
        fields = fields_of(form, strict=False)
        for key, child in sorted(value.items()):
            nested = key.partition("/")[0] if form == "patches" else form[4:] if form.startswith("map:") else fields.get(key, "value")
            yield from fill_hints(child, nested)


def answer_lines(snapshot: Snapshot, address: str) -> list[str]:
    lines = ["  Current effective answers:"]
    if address in implicated(snapshot)[0]:
        lines = ["  Unanswered [clash]", *(f"  {line}" for line in fork_lines(snapshot)), *lines]
    paired = sorted(surviving_answers(snapshot), key=lambda pair: pair[0].id)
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
    lines.append("  Postponed answers:" + ("" if pending else " none"))
    for answer in pending:
        data = record_data(answer.option)
        content = exact({key: value for key, value in data.items() if key != "accepts"}) if data else "no option named"
        lines.append(f"    {answer.id}: {content}")
        lines.extend(metadata_lines({"accepts": data["accepts"]}, "      ") if "accepts" in data else [])
        lines.extend(interaction_lines(snapshot, answer.id))
    current = {answer.id for answer in (*effective_answers(snapshot), *pending)}
    for value in recorded_choices(snapshot, (address,)):
        if isinstance(value, dict) and value.get("id") not in current:
            record = Record(value)
            option = record.child("option")
            content = {key: item for key, item in option.data.items() if key != "accepts"}
            chosen = exact(content) if option.data else "no option named"
            lines.append(f"  Earlier recorded choice {earlier_choice(snapshot, record)}: {chosen}")
            lines.extend(metadata_lines({"sets": thaw_value(option.sets())}, "    ") if option.has("sets") else [])
            lines.extend(metadata_lines({"accepts": option.value("accepts")}, "    ") if option.has("accepts") else [])
            lines.extend(interaction_lines(snapshot, record.text("id")))
    return lines


def earlier_choice(snapshot: Snapshot, record: Record) -> str:
    """How an earlier answer is named: by its identity, or, while it is in a clash, by who gave it and when."""
    identity = record.text("id")
    if identity not in implicated(snapshot)[1]:
        return f"{identity} [superseded]" if record.text("condition") == "pending" else identity
    event = snapshot.history.events[identity]
    return f"[in a clash], by {display_name(event)}, {datetime.fromisoformat(event.text('at')):%Y-%m-%d %H:%M}"


def interaction_lines(snapshot: Snapshot, identity: str) -> list[str]:
    event = snapshot.history.events.get(identity)
    if event is None:
        return []
    metadata = {key: value for key, value in event.data.items() if key not in {"before", "after", "receipt"}}
    words = []
    if metadata.get("condition") == "pending":
        words.append(f"        {postponed_words(event)}")
        metadata = {key: value for key, value in metadata.items() if key not in {"condition", "until"}}
    return [
        "      Recorded interaction:",
        *words,
        *metadata_lines(metadata, "        "),
        f"      Receipt fingerprint: {event.child('receipt').text('meaning')}",
    ]


def metadata(option: Record) -> dict[str, Value]:
    return {key: value for key, value in record_data(option).items() if key not in {"id", "label", "sets"}}


def card_authority(snapshot: Snapshot, identity: str) -> Record:
    if identity in implicated(snapshot)[0]:
        return Record({"owner": "owner", "grants": {}}, readonly=True)  # a forked decision lends no authority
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


def switch_lines(snapshot: Snapshot, address: str, option: Record) -> tuple[list[str], Snapshot]:
    if snapshot.forks:
        return ["    Answer unavailable: a clash; settle it with ogy resolve first."], option_snapshot(snapshot, option, address)
    predecessors = [a for a in effective_answers(snapshot) if a.decision == address]
    pending = [a for a in pending_answers(snapshot) if a.decision == address]
    if (not predecessors and not pending) or (len(predecessors) == 1 and predecessors[0].option.text("id") == option.text("id")):
        return [], option_snapshot(snapshot, option, address)
    try:
        transition = answer_transition(snapshot, address, option)
    except ValueError as error:
        return [f"    Switch unavailable: {error}"], snapshot
    lines = [
        f"    Closes {answer.id}{' option ' + answer.option.text('id') if answer.option.has('id') else ''}, "
        f"{postponed_words(snapshot.history.events.get(answer.id))}, on unconditional choice."
        for answer in pending
    ]
    if not predecessors:
        return lines, transition.snapshot
    lines.append(f"    Displaces {transition.predecessor} option {transition.previous_option}:")
    paths: dict[str, Value] = {}
    for target, path in transition.displaced_paths:
        members = paths.setdefault(target, [])
        if isinstance(members, list):
            members.append(list(path))
    lines.append(f"      Displaced paths: {exact(paths)}")
    for item in transition.effects:
        location = item.target + ("." + ".".join(item.path) if item.path else "")
        lines.append(f"      {item.classification}: {location}: {exact(item.before)} -> {exact(item.after)}")
    prior = predecessors[0]
    for name in ("accepts", "delegates"):
        if prior.option.has(name) and not same_literal(prior.option.value(name), option.value(name)):
            lines.append(f"      {'replaced' if option.has(name) else 'lost'} {name}:")
            lines.extend(metadata_lines({name: prior.option.value(name)}, "        "))
            if option.has(name):
                lines.append("        with:")
                lines.extend(metadata_lines({name: option.value(name)}, "          "))
    return lines, transition.snapshot


def option_lines(
    active: Snapshot, options: tuple[Record, ...], targets: set[str], calls: tuple[str, ...], proposal: Value, *, address: str
) -> list[str]:
    baseline = effective_snapshot(active)
    transitions = [switch_lines(active, address, option) for option in options]
    effects = [option_effects(baseline, option, result) for option, (_, result) in zip(options, transitions, strict=True)]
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
    for option, branch, (switching, result) in zip(options, effects, transitions, strict=True):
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
        lines.extend(switching)
        projected = call_lines(result, targets)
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


def headline_lines(entry: Record, options: tuple[Record, ...], agreed: str) -> list[str]:
    """The short plain block a reader may stop at: the question, the labels, one reason."""
    proposal = entry.value("proposal")
    chosen = Record(proposal).text("chose") if isinstance(proposal, dict) else ""
    lines = [exact(entry.value("says"))]
    lines.extend(f"  - {exact(option.value('label'))}" + (" [proposed]" if option.text("id") == chosen else "") for option in options)
    why = Record(proposal).text("why") if isinstance(proposal, dict) else ""
    if why:
        lines.append(f"  Why: {exact(why)}")
    lines.append(agreed)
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
        lines = [f"  Card: {address}"]
        changes = review_changes(snapshot, address)
        if changes and any(answer.decision == address for answer in effective_answers(snapshot)):
            lines.append("  Reopened:")
            lines.extend(f"    {exact(change)}" for change in changes)
        calls = call_lines(active, targets)
        lines.extend(option_lines(snapshot, options, targets, calls, entry.value("proposal"), address=address))
        members = grant_members(active, options)
        lines.extend(area_member_lines(members))
        lines.append(f"  Question details: {exact(details)}")
        lines.extend(answer_lines(snapshot, address))
        authority = card_authority(snapshot, address)
        lines.append(f"  Authority: {exact(authority.data)}")
        switching = any(
            a.decision == address and any(o.text("id") != a.option.text("id") for o in options) for a in effective_answers(snapshot)
        )
        lines.extend(baseline_lines(active, targets, switching=switching, calls=calls))
        lines = [*headline_lines(entry, options, agreement_line(snapshot, address)), "  Details:", *lines]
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
    history_backed = (
        snapshot.answers is None
        and not snapshot.approval_claims
        and not snapshot.hypothetical
        and not snapshot.errors
        and not snapshot.forks
    )
    return ReviewDisplay(header, tuple(cards), history_backed)
