"""Per-question dependencies shared by rendering, reopening and focused inspection."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.check.flows import mode
from ogy.check.graph import destination
from ogy.effective.assignments import effective_answers, pending_answers, prescribed_options
from ogy.effective.candidates import option_snapshot
from ogy.entries.model import address_key
from ogy.entries.records import thaw_value
from ogy.entries.values import binding_marker
from ogy.review.transitions import answer_transition

if TYPE_CHECKING:
    from ogy.entries.model import Record, Value
    from ogy.storage.snapshot import Snapshot


def relevant_targets(snapshot: Snapshot, entry: Record, options: tuple[Record, ...]) -> set[str]:
    targets = set(entry.strings("applies_to")) | set(entry.strings("uses"))
    for option in options:
        condition = option.child("delegates").child("when")
        targets.update(condition.strings("uses"))
        targets.update(condition.strings("reads"))
        targets.update(set_effects(option))
        for acceptance in option.records("accepts"):
            targets.add(acceptance.text("call"))
            targets.update(
                item.text("result") for item in acceptance.records("obligations") if address_key(item.text("result").partition("#")[0])
            )
            for outcome in acceptance.child("reviewed").records("outcomes"):
                targets.update(target for target in (destination(snapshot, outcome), outcome.text("after")) if target)
    return targets - {""}


def set_effects(option: Record) -> dict[str, Value]:
    """What an option sets, by entry; nothing while the whole map is still to be filled."""
    effects = thaw_value(option.sets())
    return effects if isinstance(effects, dict) and not binding_marker(effects) else {}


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


def retained_targets(event: Record, address: str) -> set[str]:
    """Use the exact per-question membership issued by the answered display."""
    return {
        target
        for card in event.child("receipt").child("display").records("cards")
        if card.text("id") == address
        for target in card.strings("targets")
    }


def question_targets(snapshot: Snapshot, entry: Record, options: tuple[Record, ...] | None = None) -> set[str]:
    """Retain surviving and pending choices even after candidate alternatives lose their references."""
    historical = tuple(option for owner, option in prescribed_options(snapshot) if owner == entry.address)
    leanings = (answer for answer in pending_answers(snapshot) if answer.option.has("id"))  # one may name no option
    historical += tuple(answer.option for answer in leanings if answer.decision == entry.address)
    alternatives = (*(entry.options() if options is None else options), *historical)
    targets = relevant_targets(snapshot, entry, alternatives)
    for answer in (*effective_answers(snapshot), *pending_answers(snapshot)):
        event = snapshot.history.events.get(answer.id)
        if answer.decision == entry.address and event is not None:
            targets.update(retained_targets(event, entry.address))
    related = call_targets(snapshot, targets)
    if not any(target.startswith("flow/") for target in targets):
        return related  # call_targets reaches further only from a flow, so projecting the options would add nothing
    for option in alternatives:
        try:
            projected = answer_transition(snapshot, entry.address, option).snapshot
        except ValueError:
            projected = option_snapshot(snapshot, option, entry.address)
        related.update(call_targets(projected, targets))
    return related
