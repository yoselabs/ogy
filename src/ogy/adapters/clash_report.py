"""What a settlement did, in plain words: each choice as it now stands and each question it leaves to be asked again."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.adapters.clash_words import value_words
from ogy.effective.assignments import effective_answers
from ogy.entries.values import is_missing
from ogy.events.history_writes import CARD, chosen_option, field_path, is_answer, option_value
from ogy.review.review_history import changed_cards

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ogy.adapters.clash_words import Telling
    from ogy.entries.model import Record
    from ogy.entries.values import Value
    from ogy.events.history_resolve import Clash

__all__ = ["settled"]

LAST = "Next: git add the entries and git commit, then ogy review."


def with_unit(value: Value, unit: str) -> str:
    return f"{value_words(value)} {unit}" if unit and not is_missing(value) else value_words(value)


def postponed(telling: Telling, key: str) -> bool:
    return telling.event(key).text("condition") == "pending"


def choice_words(before: Telling, after: Telling, record: Record, unseated: list[str], *, same: Sequence[str], follower: str) -> str:
    """One chosen option as it now stands; empty for a card left without an answer."""
    target, path = record.text("target"), field_path(record)
    option = chosen_option(record)
    holders, value = option.strings("events"), option_value(option)
    if path == CARD:
        if is_missing(value) or not holders:
            return ""
        key = holders[0]
        also = [other for other in same if before.label(other) == before.label(key) and other != key]
        lost = [name for name in unseated if before.event(name).child("choice").text("decision") == target and name not in also]
        kept = "".join(f" {name}'s answer stays in the history, not counted." for name in dict.fromkeys(map(before.name, lost)))
        names = " and ".join(dict.fromkeys(map(before.name, [key, *also])))
        counted = f"; {before.name(key)}'s answer is the one counted" if also else ""
        return f"  {after.question(target)} {before.label(key).rstrip('.')} ({names}{counted}).{kept}"
    entry = after.snapshot.entries.get(target)
    line = f"  {after.title(target, path)}: {with_unit(value, entry.text('unit') if entry and path == ('value',) else '')}."
    if follower and holders:
        taken = " and ".join(f'{before.name(key)}\'s answer "{before.label(key)}"' for key in holders)
        line += f" The history shows: kept by {follower}, taken from {taken}."
    return line


def settled(before: Telling, clash: Clash, after: Telling, closing: str = "") -> list[str]:
    """What this settlement did: each choice as it now stands, and each question left to be asked again. `closing` says what is
    left in Git when the settlement was staged; without it the files still need `git add`."""
    history, old = after.snapshot.history, before.snapshot.history
    fresh = {key: event for key, event in history.events.items() if key not in old.events}
    if not fresh:
        return ["Written. Nothing was chosen, so nothing is recorded.", closing or LAST]
    [(identity, event)] = fresh.items()
    tied = {choice.id for choice in clash.choices if choice.tied}
    later = {choice.id for choice in clash.choices if choice.when}
    records = event.child("resolve").records("choices")
    count = sum(record.text("choice") not in tied for record in records)
    unseated = sorted(key for key in history.set_aside - old.set_aside if is_answer(history.events[key]))
    lines = [f"Settled, {count} {'choice' if count == 1 else 'choices'}."]
    same = {(choice.id, name): option.also for choice in clash.choices for name, option in choice.options}
    for record in records:
        follower = after.name(identity) if record.text("choice") in later else ""
        repeats = same.get((record.text("choice"), record.text("chosen")), ())
        if line := choice_words(before, after, record, unseated, same=repeats, follower=follower):
            lines.append(line)
    chosen = {record.text("target"): chosen_option(record).strings("events") for record in records if field_path(record) == CARD}
    # A chosen postponement is said above, once: it is not also open.
    waiting = {target for target, holders in chosen.items() if holders and postponed(before, holders[0])}
    cards = {history.events[key].child("choice").text("decision") for key in unseated} | set(chosen)
    reopened = sorted(cards - waiting - {answer.decision for answer in effective_answers(after.snapshot)})
    said = {key for keys in same.values() for key in keys if chosen.get(history.events[key].child("choice").text("decision"))}
    for card in reopened:
        lost = [key for key in unseated if history.events[key].child("choice").text("decision") == card]
        said |= set(lost)
        kept = "".join(f" {name}'s answer stays in the history, not counted." for name in dict.fromkeys(map(before.name, lost)))
        lines.append(f'  Open again: "{after.question(card)}"{kept}')
    # Only what this settlement causes: a card review was asking again before it is not its news.
    lines += changed_under(after, frozenset(changed_cards(after.snapshot)) - frozenset(changed_cards(before.snapshot)))
    lines += [
        f"  {before.answered(key)} stays in the history, not counted."
        for key in unseated
        if key not in said and not chosen.get(history.events[key].child("choice").text("decision"))
    ]
    return [*lines, closing or LAST]


def changed_under(after: Telling, cards: frozenset[str]) -> list[str]:
    """An answer that still counts but was given before something it rests on changed."""
    lines = []
    for card in sorted(cards):
        held = sorted(answer.id for answer in effective_answers(after.snapshot) if answer.decision == card)
        who = " and ".join(dict.fromkeys(map(after.name, held)))
        chosen = after.label(held[-1]).rstrip(".")
        lines.append(f'  Open again: "{after.question(card)}" What it rests on changed since {who} answered "{chosen}".')
    return lines
