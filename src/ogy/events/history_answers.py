"""Decode reviewed answer content; assignments alone owns effective projection."""

from __future__ import annotations

from typing import cast

from ogy.entries.model import EffectiveAnswer, Record, Supersession, Value
from ogy.entries.records import thaw_value
from ogy.events.history_events import references, require
from ogy.events.history_moves import withdrawn_with_content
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
    before, after = references(event.value("before")), references(event.value("after"))
    for target, patch in effects.items() if isinstance(effects, dict) else ():
        require(target in after, f"answer effect target missing from transition: {target}")
        ref = after[target]
        if ref is None and before.get(target) is None and isinstance(patch, dict):
            continue  # removed earlier, it stays out: the history check holds that something removed it
        if patch is None:
            require(ref is None, f"answer effect contradicts recorded removal: {target}")
        else:
            require(isinstance(ref, str) and isinstance(patch, dict), f"answer effect requires recorded content: {target}")
            if isinstance(ref, str) and isinstance(patch, dict):
                recorded = Record(history.resolve(target, ref, entries))
                require(recorded.patched(Record(patch)) == recorded, f"answer effect contradicts recorded result: {target}")

    require_only_set_changes(history, event, effects, after, entries)


def require_only_set_changes(history: History, event: Record, effects: object, after: dict[str, Value], entries: dict[str, Record]) -> None:
    """An answer changes what its option sets, its own decision and what it supersedes; nothing else (answer-after-matches-its-sets)."""
    before = references(event.value("before"))
    sets = effects if isinstance(effects, dict) else {}
    supersedes = event.records("supersedes")
    allowed = {*sets, event.child("choice").text("decision"), *(item.text("target") for item in supersedes)}
    freed = cast("frozenset[str] | None", history.memo.get("freed"))
    if freed is None:  # one pass over the events, not one per answer
        freed = history.memo["freed"] = withdrawn_with_content(history.stored_events)
    for target in sorted({*before, *after}):
        if (target not in entries or target in freed) and target not in sets:
            continue  # a set rule withdrawn later left the option's sets; the history keeps what the answer then changed
        changed = before.get(target) != after.get(target)
        require(not changed or target in allowed, f"answer changes more than its option sets: {target}")
        patch, was, now = sets.get(target), before.get(target), after.get(target)
        if supersedes or not isinstance(patch, dict) or not isinstance(was, str) or not isinstance(now, str):
            continue
        expected = Record(history.resolve(target, was, entries)).patched(Record(patch))
        require(expected == Record(history.resolve(target, now, entries)), f"answer changes more than its option sets: {target}")
