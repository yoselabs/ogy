"""The impact of an answer, previewed: each option's answer is built and checked as `answer` does it, and never saved."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from ogy.check.readiness import exact
from ogy.entries.field_fills import bind_options
from ogy.entries.identities import collision_key
from ogy.entries.model import Record
from ogy.entries.records import record_data
from ogy.entries.values import is_missing
from ogy.events.history import extend_history
from ogy.events.history_events import new_event
from ogy.review.impact import Choice, Impact, impact_text
from ogy.review.impact_words import question
from ogy.review.review_cards import review_cards
from ogy.review.review_dependencies import set_effects
from ogy.review.review_display import build_receipt
from ogy.review.stays_out import came_back, left_out, returning, story
from ogy.review.transitions import answer_transition, classified_effects
from ogy.write.answers import answer_data
from ogy.write.protection import check_history, protect_batch
from ogy.write.transactions import check_base

if TYPE_CHECKING:
    from ogy.effective.links import Finding
    from ogy.entries.model import Value
    from ogy.storage.snapshot import Snapshot


class RefusedError(ValueError):
    """What `answer` would say instead of saving."""


def answered(snapshot: Snapshot, decision: str, option: str, receipt: dict[str, Value], *, protect: bool) -> Snapshot:
    """The base as `answer` would leave it: its own event builder, then the protection it runs before saving. The integrity
    pass over the whole base that follows there is left out: it costs seconds per option. So is the protection where the answer
    has nothing it could overwrite (`protect`): it costs as much."""
    record = Record({"decision": decision, "option": option, "fills": {}})
    data, content = answer_data(snapshot, record, receipt, said="preview", where="preview", by="owner", delegated=None)
    identity, event = new_event(data)
    history = extend_history(snapshot.history, {identity: record_data(event)}, content)
    if not protect:
        return replace(snapshot, history=history)
    authority = replace(snapshot, history=history)
    candidate = replace(snapshot, entries=dict(snapshot.entries), subjects={}, history=history)
    with authority.trusted_index() as trusted, candidate.trusted_index() as proposed:
        projected, findings = protect_batch(trusted, proposed, [], replay_base=snapshot)
    if findings := (*check_base(snapshot), *findings):
        raise RefusedError("; ".join(dict.fromkeys(refused_words(snapshot, finding) for finding in findings)))
    return replace(projected, history=history, answers=None, hypothetical=False)


def refused_words(snapshot: Snapshot, finding: Finding) -> str:
    """One protection finding for the owner: whose answer wrote what this one would overwrite."""
    holders = [address for address in finding.addresses if address.startswith("decision/") and address != finding.subject]
    if not holders:
        return f"{finding.subject}: {finding.text}"
    return f"it would overwrite {finding.subject}, set by the answer to {', '.join(question(snapshot, a) for a in holders)}"


def refusal(snapshot: Snapshot, option: Record, error: ValueError) -> str:
    """The refusal in words. One concerns a removed entry: an answer that never had it names it, and would bring it back."""
    text = str(error)
    reserved = {collision_key(name) for name in snapshot.reserved_ids}
    if "retired identity" not in text:
        return text
    gone = sorted(t for t in set_effects(option) if t not in snapshot.entries and collision_key(t.partition("/")[2]) in reserved)
    if not gone:
        return text
    return f"it would bring back {', '.join(gone)}, removed by an earlier answer; a removed entry never returns"


def impact_options(snapshot: Snapshot, decision: str) -> tuple[Record, ...]:
    return bind_options(snapshot.entries[decision], {})


def writes(before: Snapshot, after: Snapshot, targets: set[str], incoming: dict[str, Value]) -> Choice:
    """What the answer itself changes: a created or removed entry in one line, otherwise one line per changed field."""
    lines: list[str] = []
    created = tuple(sorted(t for t in targets if t not in before.entries and t in after.entries))
    removed = tuple(sorted(t for t in targets if t in before.entries and t not in after.entries))
    fields = [
        item
        for item in classified_effects(before, after, targets - {*created, *removed}, incoming)
        if item.classification != "retained" and not isinstance(item.after, dict)
    ]
    lines.extend(f"{target}: created" for target in created)
    lines.extend(f"{target}: removed" for target in removed)
    for item in fields:
        old, new = ("absent" if is_missing(value) else exact(value) for value in (item.before, item.after))
        lines.append(f"{item.target}.{'.'.join(item.path)}: {old} -> {new}")
    return Choice("", tuple(lines), len(fields), created, removed)


def preview(impact: Impact, decision: str, option: Record, receipt: dict[str, Value], *, drifted: bool) -> Choice:
    snapshot, name = impact.snapshot, option.text("id")
    try:
        holds = any(item.decision == decision for item in impact.base.prescribed)
        after = answered(snapshot, decision, name, receipt, protect=drifted or holds or bool(set_effects(option)))
        targets = set(answer_transition(snapshot, decision, option).targets) - {decision}
        changed = writes(impact.base.active, after, targets, set_effects(option))
        with after.trusted_index() as saved:  # only read from here
            held = impact.answers.get(decision)
            if held is not None and (old := held.option.text("id")) != name:
                back = tuple(sorted(returning(saved, decision, old)))
                told = "; ".join(filter(None, (story(left_out(saved, decision, old)), came_back(snapshot, saved))))
                changed = replace(changed, returning=back, stays=told)
            return replace(changed, option=name, asked=tuple(impact.asked(saved, saved).items()))
    except ValueError as error:
        return Choice(name, refused=refusal(snapshot, option, error))


def preview_text(snapshot: Snapshot, decision: str, option: str | None) -> tuple[str, frozenset[str]]:
    """The preview, and the decisions it lists one by one. ValueError: `decision` has no such option."""
    impact = Impact(snapshot)
    options = impact_options(snapshot, decision)
    if option is not None:
        options = tuple(item for item in options if item.text("id") == option)
        if not options:
            message = f"unknown option for {decision}: {option}"
            raise ValueError(message)
    try:
        receipt = build_receipt(review_cards(snapshot, [decision]))
    except ValueError as error:
        return f"{decision}: no preview: {error}\n", frozenset()
    drifted = bool(check_history(snapshot, snapshot))  # a value edited since its answer: every answer is then refused or not by name
    choices = [preview(impact, decision, item, receipt, drifted=drifted) for item in options]
    return impact_text(impact, decision, choices, detail=option is not None)
