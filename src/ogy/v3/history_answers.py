"""Decode reviewed answer content; assignments alone owns effective projection."""

from __future__ import annotations

from typing import cast

from ogy.v3.field_fills import FieldFill, bind_fills, validate_fills
from ogy.v3.history_events import references, require
from ogy.v3.model import EffectiveAnswer, Record, Supersession, Value, record_data, validate
from ogy.v3.records import thaw_value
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
        filled: list[FieldFill] = []
        option = bind_fills(record_data(options[0]), "Option", supplied, used, filled)
        require(used == supplied.keys(), "answer fills contain unused names")
        validate_fills(option, filled)
        validate(option, "Option")
        chosen = Record(option)
        if event.text("condition") != "pending":
            require(chosen.known(), "effective answer requires a fully resolved reviewed option")
            validate_effects(history, event, chosen, entries)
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


def validate_effects(history: History, event: Record, option: Record, entries: dict[str, Record]) -> None:
    """Recorded results must already satisfy every named sparse effect."""
    effects = thaw_value(option.sets())
    after = references(event.value("after"))
    for target, patch in effects.items() if isinstance(effects, dict) else ():
        require(target in after, f"answer effect target missing from transition: {target}")
        ref = after[target]
        if patch is None:
            require(ref is None, f"answer effect contradicts recorded removal: {target}")
        else:
            require(isinstance(ref, str) and isinstance(patch, dict), f"answer effect requires recorded content: {target}")
            if isinstance(ref, str) and isinstance(patch, dict):
                recorded = Record(history.resolve(target, ref, entries))
                require(recorded.patched(Record(patch)) == recorded, f"answer effect contradicts recorded result: {target}")
