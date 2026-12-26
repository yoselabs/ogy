"""What a question of a clash must also tell: that it was settled twice, what a value went through before its last change, and
which answered cards a choice would ask again."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, product
from math import prod
from typing import TYPE_CHECKING

from ogy.adapters.clash_words import Telling, value_words
from ogy.effective.assignments import effective_answers
from ogy.entries.fingerprints import fingerprint
from ogy.entries.values import is_missing
from ogy.events.history_plan import active
from ogy.events.history_resolve import Pick, settle
from ogy.events.history_writes import CARD, at, choices_of, chosen_option, field_path, in_chain, legacy, option_value
from ogy.review.review_history import review_base, review_changes
from ogy.write.resolve import preview

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from ogy.entries.model import Record
    from ogy.entries.values import Value
    from ogy.events.history_plan import Choice
    from ogy.events.history_resolve import Clash
    from ogy.storage.snapshot import Snapshot

__all__ = ["Notes", "earlier_changes", "reopened_cards", "reopenings", "rivals"]

COMBINATIONS = 64  # more ways to choose than this are not tried one by one; the report still says what was asked again

UNTRIED = "Some choices may ask an answered question again; the report after settling says which."

type Picks = frozenset[tuple[str, str]]


def chosen_words(telling: Telling, record: Record) -> str:
    option = chosen_option(record)
    value, holders = option_value(option), option.strings("events")
    if field_path(record) != CARD:
        return value_words(value)
    return "none of these" if is_missing(value) or not holders else f'"{telling.label(holders[0])}"'


def rivals(telling: Telling, clash: Clash, choice: Choice) -> list[str]:
    """Two settlements of this question, made apart, that chose differently: without this it reads like the first clash."""
    ledger = clash.ledger
    found = [
        (key, record)
        for key, event in ledger.events.items()
        if event.text("operation") == "resolve" and not legacy(event)
        for record in choices_of(event)
        if record.text("target") == choice.target and field_path(record) == choice.path
    ]
    latest = [(key, record) for key, record in found if not any(key != other and key in ledger.ancestors[other] for other, _ in found)]
    if len({fingerprint(option_value(chosen_option(record))) for _, record in latest}) < 2:
        return []
    latest.sort(key=lambda item: (telling.event(item[0]).text("at"), item[0]))
    lines = ["  It was settled more than once, apart, and the choices differ:"]
    lines += [
        f"    {telling.name(key)}, {telling.day(key)}, chose {chosen_words(telling, record).rstrip('.')}"
        f': "{" ".join(record.text("said").split())}"'
        for key, record in latest
    ]
    return lines


def steps(clash: Clash, choice: Choice, holder: str, common: frozenset[str]) -> list[tuple[str, Value, Value]]:
    """Each change of the field on the way to what `holder` wrote, oldest first, after what every side had seen."""
    ledger = clash.ledger
    found = []
    for key in sorted((ledger.ancestors[holder] | {holder}) - common, key=lambda name: (len(ledger.ancestors[name]), name)):
        event = ledger.events[key]
        if event.text("operation") == "resolve" or not in_chain(event, choice.target):
            continue
        before = at(ledger.version(key, choice.target, "before"), choice.path)
        after = at(ledger.version(key, choice.target, "after"), choice.path)
        if before != after:
            found.append((key, before, after))
    return found


def earlier_changes(telling: Telling, clash: Clash, choice: Choice, holders: Sequence[str]) -> list[str]:
    """A side that changed another person's value, not the one the question says it was: that value is said too."""
    was = next((option.value for _, option in choice.options if option.as_before), None)
    every = [key for _, option in choice.options for key in option.events]
    if was is None or not every:
        return []
    common = frozenset.intersection(*(frozenset(clash.ledger.ancestors[key]) - {key} for key in every))
    lines: dict[str, None] = {}
    for holder in holders:
        chain = steps(clash, choice, holder, common)
        if not chain or (len(chain) == 1 and chain[0][1] == was):
            continue
        made = [f"{telling.name(key)} had made it {value_words(after)}" for key, _, after in chain[:-1]]
        key, _, after = chain[-1]
        if chain[0][1] != was:
            made.insert(0, f"it read {value_words(chain[0][1])}")
        last = f"{telling.name(key)} changed that to {value_words(after)}"
        lines[", ".join([*made, last])] = None
    return list(lines)


def reopened_cards(snapshot: Snapshot) -> frozenset[str]:
    """The answered cards review asks again, because something they rest on changed."""
    base = review_base(snapshot)
    answered = {answer.decision for answer in effective_answers(snapshot)}
    return frozenset(decision for decision in answered if review_changes(snapshot, decision, base))


@dataclass(frozen=True)
class Notes:
    lines: Mapping[tuple[str, str], tuple[str, ...]]  # by (question, option)
    always: tuple[str, ...] = ()

    def of(self, question: str, option: str) -> tuple[str, ...]:
        return self.lines.get((question, option), ())


def outcomes(snapshot: Snapshot, clash: Clash) -> dict[Picks, frozenset[str]]:
    """Every complete way to choose, to the cards it would newly ask again; a way ogy would refuse is left out."""
    questions = [choice for choice in clash.choices if not choice.tied]
    standing = reopened_cards(snapshot)  # asked again already, whatever is chosen: no choice causes it
    found: dict[Picks, frozenset[str]] = {}
    for names in product(*([name for name, _ in choice.options] for choice in questions)):
        every = {choice.id: name for choice, name in zip(questions, names, strict=True)}
        picks = frozenset((choice.id, every[choice.id]) for choice in active(questions, every))
        if picks in found:
            continue
        try:
            settlement = settle(clash, snapshot.entries, {number: Pick(name, "-") for number, name in picks}, where="-")
            found[picks] = reopened_cards(preview(snapshot, settlement)) - standing
        except ValueError:
            continue
    return found


def least(found: Mapping[Picks, frozenset[str]], card: str) -> list[Picks]:
    """The smallest sets of picks that each, alone, make `card` asked again."""
    result: list[Picks] = []
    for picks in sorted((picks for picks, cards in found.items() if card in cards), key=sorted):
        for size in range(len(picks) + 1):
            enough = [
                frozenset(part)
                for part in combinations(sorted(picks), size)
                if all(card in cards for other, cards in found.items() if other >= frozenset(part))
            ]
            if enough:
                result += [part for part in enough if part not in result]
                break
    return result


def reopenings(snapshot: Snapshot, clash: Clash) -> Notes:
    """Which option asks which answered card again, said under the last question that decides it."""
    if prod(len(choice.options) for choice in clash.choices if not choice.tied) > COMBINATIONS:
        return Notes({}, (UNTRIED,))
    found = outcomes(snapshot, clash)
    conditions: dict[tuple[tuple[str, str], str], dict[str, None]] = {}
    always = []
    telling = Telling(snapshot, {})
    for card in sorted(frozenset().union(*found.values())):
        for part in least(found, card):
            if not part:
                always.append(f'Whatever is chosen, "{telling.question(card)}" will be asked again.')
                continue
            *rest, last = sorted(part, key=lambda pick: int(pick[0]))
            when = " and ".join(f"{number} is {name}" for number, name in rest)
            conditions.setdefault((last, card), {})[when] = None
    lines: dict[tuple[str, str], tuple[str, ...]] = {}
    for (pick, card), when in conditions.items():
        condition = "" if "" in when else f", if {', or '.join(when)}"
        lines[pick] = (*lines.get(pick, ()), f'"{telling.question(card)}" will be asked again{condition}')
    return Notes(lines, tuple(always))
