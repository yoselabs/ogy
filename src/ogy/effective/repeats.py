"""One answer given twice counts once (decision/same-answer-twice): which of the two counts, and which repeat it."""

from __future__ import annotations

import json
from dataclasses import replace
from typing import TYPE_CHECKING

from ogy.entries.model import literal_data
from ogy.events.same_answer import card_value, counting_order, same_answer

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.entries.model import EffectiveAnswer, Record
    from ogy.events.same_answer import Read

__all__ = ["counted_once"]


def displaced(reviewed: tuple[EffectiveAnswer, ...]) -> set[str]:
    """The answers a later one replaced on their own card; a postponement replaces no answer in force."""
    cards = {answer.id: answer.decision for answer in reviewed}
    in_force = {answer.id for answer in reviewed if answer.effective}
    return {
        edge.answer
        for answer in reviewed
        for edge in answer.supersedes
        if edge.answer != answer.id and edge.target == cards.get(edge.answer) and (answer.effective or edge.answer not in in_force)
    }


def counted_once(
    events: Mapping[str, Record], reviewed: tuple[EffectiveAnswer, ...], read: Read
) -> tuple[tuple[EffectiveAnswer, ...], dict[str, tuple[str, ...]]]:
    """`reviewed` with each answer still standing twice kept once, and for each kept one the ids of its repeats."""
    gone = displaced(reviewed)
    alike: dict[tuple[str, str], list[EffectiveAnswer]] = {}
    for answer in reviewed:
        event = events.get(answer.id)
        if event is not None and answer.id not in gone:
            card = json.dumps(literal_data(card_value(event)), sort_keys=True)
            alike.setdefault((answer.decision, card), []).append(answer)
    groups: dict[str, list[EffectiveAnswer]] = {}
    for found in alike.values():
        if len(found) > 1:  # the rest is compared only where two answers already chose alike
            for answer in found:
                groups.setdefault(same_answer(events[answer.id], read, events), []).append(answer)
    repeats: dict[str, tuple[str, ...]] = {}
    merged: dict[str, EffectiveAnswer] = {}
    dropped: set[str] = set()
    for group in groups.values():
        if len(group) < 2:
            continue
        first, *others = sorted(group, key=lambda answer: counting_order(events[answer.id], answer.id))
        repeats[first.id] = tuple(answer.id for answer in others)
        dropped.update(repeats[first.id])
        # What any of them replaced stays replaced.
        edges = dict.fromkeys(edge for answer in (first, *others) for edge in answer.supersedes)
        merged[first.id] = replace(first, supersedes=tuple(edges))
    return tuple(merged.get(answer.id, answer) for answer in reviewed if answer.id not in dropped), repeats
