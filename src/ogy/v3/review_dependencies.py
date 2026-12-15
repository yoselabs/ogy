"""Per-question dependencies shared by rendering, reopening and focused inspection."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.assignments import effective_answers, pending_answers, prescribed_options
from ogy.v3.candidates import option_snapshot
from ogy.v3.flows import mode
from ogy.v3.graph import destination
from ogy.v3.history_keys import address_key
from ogy.v3.model import Record
from ogy.v3.records import thaw_value
from ogy.v3.values import binding_marker

if TYPE_CHECKING:
    from ogy.v3.snapshot import Snapshot


def relevant_targets(snapshot: Snapshot, entry: Record, options: tuple[Record, ...]) -> set[str]:
    targets = set(entry.strings("applies_to")) | set(entry.strings("uses"))
    for option in options:
        effects = thaw_value(option.sets())
        if isinstance(effects, dict) and not binding_marker(effects):
            targets.update(effects)
        for acceptance in option.records("accepts"):
            targets.add(acceptance.text("call"))
            targets.update(
                item.text("result") for item in acceptance.records("obligations") if address_key(item.text("result").partition("#")[0])
            )
            for outcome in acceptance.child("reviewed").records("outcomes"):
                targets.update(target for target in (destination(snapshot, outcome), outcome.text("after")) if target)
    return targets - {""}


def call_targets(snapshot: Snapshot, targets: set[str]) -> set[str]:
    """Bind complete results and the actions and timers read by call handling checks."""
    reached = set(targets)
    pending = True
    while pending:
        related = set(reached)
        for flow in snapshot.flows():
            for step in flow.records("steps"):
                if flow.address not in reached and f"{flow.address}#steps/{step.text('id')}" not in reached:
                    continue
                if not step.has("to") and mode(step) != "call":
                    continue
                related.update(snapshot.completions(step.text("to")))
                for outcome in step.records("outcomes"):
                    related.update(target for target in (destination(snapshot, outcome), outcome.text("after")) if target)
        pending = related != reached
        reached = related
    return reached


def option_targets(snapshot: Snapshot, entry: Record, options: tuple[Record, ...]) -> set[str]:
    targets = relevant_targets(snapshot, entry, options)
    related = call_targets(snapshot, targets)
    for option in options:
        related.update(call_targets(option_snapshot(snapshot, option), targets))
    return targets | related


def retained_targets(snapshot: Snapshot, event: Record, entry: Record, option: Record) -> set[str]:
    """Scope a batch receipt's union to this question's own references and call results."""
    options = (*entry.options(), option)
    scope = option_targets(snapshot, entry, options)
    callees = set()
    for alternative in options:
        for acceptance in alternative.records("accepts"):
            callee = acceptance.child("reviewed").text("to")
            if callee:
                callees.add(callee)
    for flow in snapshot.flows():
        for step in flow.records("steps"):
            if flow.address in scope or f"{flow.address}#steps/{step.text('id')}" in scope:
                callees.add(step.text("to"))
    return {
        target
        for target in event.child("receipt").child("targets").data
        if target in scope or any(target.startswith(f"{callee}#outcomes/") for callee in callees if callee)
    }


def question_targets(snapshot: Snapshot, entry: Record, options: tuple[Record, ...] | None = None) -> set[str]:
    """Retain surviving and pending choices even after candidate alternatives lose their references."""
    historical = tuple(option for owner, option in prescribed_options(snapshot) if owner == entry.address)
    historical += tuple(answer.option for answer in pending_answers(snapshot) if answer.decision == entry.address)
    targets = option_targets(snapshot, entry, (*(entry.options() if options is None else options), *historical))
    for answer in (*effective_answers(snapshot), *pending_answers(snapshot)):
        event = snapshot.history.events.get(answer.id)
        if answer.decision == entry.address and event is not None:
            ref = event.child("before").text(entry.address)
            before = Record(snapshot.history.resolve(entry.address, ref, snapshot.entries))
            targets.update(retained_targets(snapshot, event, before, answer.option))
    return targets
