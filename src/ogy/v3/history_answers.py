"""Decode reviewed answer content; assignments alone owns effective projection."""

from __future__ import annotations

from typing import cast

from ogy.v3.field_fills import bind_fills
from ogy.v3.history_events import references, require
from ogy.v3.model import EffectiveAnswer, Record, Supersession, Value, record_data, validate
lazy from ogy.v3.history import History


def reviewed_answers(history: History, entries: dict[str, Record]) -> tuple[EffectiveAnswer, ...]:
    """Select from the immutable pre-choice decision, never its current options."""
    answers = []
    for key, event in history.events.items():
        if event.text("operation") != "answer":
            continue
        choice = event.child("choice")
        decision = choice.text("decision")
        ref = references(event.value("before"))[decision]
        require(isinstance(ref, str), "answer requires its reviewed decision")
        if not isinstance(ref, str):
            continue
        baseline = Record(history.resolve(decision, ref, entries))
        options = [option for option in baseline.options() if option.text("id") == choice.text("option")]
        require(len(options) == 1, "answer requires exactly one reviewed option")
        fills = choice.value("fills")
        supplied: dict[str, Value] = fills if isinstance(fills, dict) else {}
        used: set[str] = set()
        option = bind_fills(record_data(options[0]), "Option", supplied, used, [])
        require(used == supplied.keys(), "answer fills contain unused names")
        validate(option, "Option")
        answers.append(
            EffectiveAnswer(
                key,
                decision,
                Record(option),
                tuple(
                    Supersession(
                        item.text("event"),
                        item.text("target"),
                        tuple(tuple(path) for path in cast("list[list[str]]", item.value("fields"))) or ((),),
                    )
                    for item in event.records("supersedes")
                ),
                effective=event.text("condition") != "pending",
            )
        )
    return tuple(answers)
