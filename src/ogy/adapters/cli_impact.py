"""The impact of an answer, previewed: each option's answer is built exactly as `answer` builds it and never saved."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from ogy.entries.field_fills import bind_options
from ogy.entries.model import Record
from ogy.entries.records import record_data, thaw_value
from ogy.entries.values import binding_marker
from ogy.events.history import extend_history
from ogy.events.history_events import new_event
from ogy.review.impact import Choice, Impact, impact_text, write_lines
from ogy.review.review_cards import review_cards
from ogy.review.review_display import build_receipt
from ogy.review.transitions import answer_transition
from ogy.write.answers import answer_data

if TYPE_CHECKING:
    from ogy.entries.model import Value
    from ogy.storage.snapshot import Snapshot


def preview(impact: Impact, decision: str, option: Record, receipt: dict[str, Value]) -> Choice:
    snapshot, name = impact.snapshot, option.text("id")
    record: dict[str, Value] = {"decision": decision, "option": name, "fills": {}}
    try:
        data, content = answer_data(snapshot, Record(record), receipt, said="preview", where="preview", by="owner", delegated=None)
        identity, event = new_event(data)
        history = extend_history(snapshot.history, {identity: record_data(event)}, content)
        transition = answer_transition(snapshot, decision, option)
    except ValueError as error:
        return Choice(name, (), (), str(error))
    after = replace(transition.apply(snapshot), history=history)
    active = replace(transition.apply(impact.base.active), history=history)
    effects = thaw_value(option.sets())
    incoming: dict[str, Value] = effects if isinstance(effects, dict) and not binding_marker(effects) else {}
    targets = set(transition.targets) - {decision}
    writes = write_lines(impact.base.active, active, targets, incoming)
    with after.trusted_index() as saved:  # only read from here
        if active.entries == saved.entries:  # no drifted value: one effective view to build, not two
            return Choice(name, writes, tuple(sorted(impact.asked(saved, saved))))
        with active.trusted_index() as shown:
            return Choice(name, writes, tuple(sorted(impact.asked(saved, shown))))


def preview_text(snapshot: Snapshot, decision: str, option: str | None) -> tuple[str, frozenset[str]]:
    """The preview, and the entries it names one by one. ValueError: `decision` has no such option."""
    impact = Impact(snapshot)
    options = bind_options(impact.decisions[decision], {})
    if option is not None:
        options = tuple(item for item in options if item.text("id") == option)
        if not options:
            message = f"unknown option for {decision}: {option}"
            raise ValueError(message)
    try:
        receipt = build_receipt(review_cards(snapshot, [decision]))
    except ValueError as error:
        return f"answering {decision}: no preview: {error}\n", frozenset()
    choices = [preview(impact, decision, item, receipt) for item in options]
    text = impact_text(impact, decision, choices, detail=option is not None)
    if option is None:
        return text, frozenset()
    return text, frozenset({*impact.reach(decision)[0], *choices[0].asked})
