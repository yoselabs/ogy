"""Decode reviewed answer content; assignments alone owns effective projection."""

from __future__ import annotations

from typing import cast

from ogy.entries.model import EffectiveAnswer, Record, Supersession
from ogy.entries.records import thaw_value
from ogy.events.history_events import references, require
lazy from ogy.events.history import History


def reviewed_answers(history: History, entries: dict[str, Record]) -> tuple[EffectiveAnswer, ...]:
    """Select from the immutable pre-choice decision, never its current options."""
    answers = []
    for key, event in history.events.items():
        if event.text("operation") != "answer" or key in history.set_aside:
            continue
        choice = event.child("choice")
        decision = choice.text("decision")
        chosen = history.reviewed_option(event, entries)
        if event.text("condition") != "pending":
            require(chosen.known(), "effective answer requires a fully resolved reviewed option")
            validate_effects(history, event, chosen, entries)
        answers.append(
            EffectiveAnswer(
                key,
                decision,
                chosen,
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
