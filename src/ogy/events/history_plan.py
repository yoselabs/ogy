from __future__ import annotations

import json
from dataclasses import dataclass, replace
from itertools import combinations
from string import ascii_lowercase
from typing import TYPE_CHECKING

from ogy.entries.fields import changed_values
from ogy.entries.model import literal_data, same_literal
from ogy.entries.values import Unresolved, Value, is_missing
from ogy.events.history_events import require
from ogy.events.history_merge import applied, aside_within, common_to, competing, fold, touching, with_history
from ogy.events.history_writes import (
    CARD,
    at,
    choices_of,
    event_writes,
    field_path,
    in_chain,
    is_answer,
    legacy,
    lifted,
    overlap,
    reduced,
    related,
    removes,
)
from ogy.events.same_answer import counting_order

if TYPE_CHECKING:
    from collections.abc import Collection, Iterable, Mapping

    from ogy.events.history_writes import Ledger, Path, Write

WAY_OUT = "Undo the merge in Git and make the change again on top; nothing was changed"


@dataclass(frozen=True)
class Option:
    value: Value
    events: tuple[str, ...]
    set_aside: tuple[str, ...]
    as_before: bool = False
    stays: bool = False
    also: tuple[str, ...] = ()

    @property
    def said_by(self) -> tuple[str, ...]:
        return (*self.events, *self.also)


@dataclass(frozen=True)
class Choice:
    target: str
    path: Path
    options: tuple[tuple[str, Option], ...]
    withheld: tuple[str, ...] = ()
    when: tuple[tuple[str, str], ...] = ()
    id: str = ""
    tied: tuple[tuple[str, str, str], ...] = ()

    def option(self, name: str) -> Option | None:
        return dict(self.options).get(name)


def replayed(ledger: Ledger, target: str, keys: Collection[str]) -> Value:
    merged = fold(ledger, target, keys)
    if merged is not None:
        return merged.image
    chain = sorted((key for key in keys if in_chain(ledger.events[key], target)), key=lambda key: (len(ledger.ancestors[key]), key))
    if not chain:
        return Unresolved.MISSING
    image = ledger.version(chain[0], target, "before")
    for key in chain:
        image = applied(ledger, key, target, image)
    return image


def earlier(ledger: Ledger, target: str, originals: Collection[str]) -> Value:
    shared = (common_to(ledger, originals) - set(originals)) & touching(ledger, target)
    if any(in_chain(ledger.events[key], target) for key in shared):
        return replayed(ledger, target, shared)
    first = min(originals, key=lambda key: (len(ledger.ancestors[key]), key))
    return ledger.version(first, target, "before")


def cliques(members: list[int], agree: Mapping[int, set[int]]) -> list[list[int]]:
    found: list[list[int]] = []

    def grow(taken: set[int], left: set[int], seen: set[int]) -> None:
        if not left and not seen:
            found.append(sorted(taken))
        for item in sorted(left):
            grow(taken | {item}, left & agree[item], seen & agree[item])
            left = left - {item}
            seen = seen | {item}

    grow(set(), set(members), set())
    return found


def answers_among(writes: Iterable[Write]) -> set[str]:
    return {write.event for write in writes if write.path == CARD}


def written_values(ledger: Ledger, target: str, path: Path, group: list[Write]) -> list[tuple[Value, set[str]]]:
    if path == CARD:
        return [(write.value, set(write.originals)) for write in group]

    def value(writes: list[Write]) -> Value:
        altering = {write.event for write in writes if write.changed}
        if not altering:
            return writes[0].value
        return at(replayed(ledger, target, with_history(ledger, altering) & touching(ledger, target)), path)

    alone = [value([write]) for write in group]

    def together(left: int, right: int) -> bool:
        one, other = group[left], group[right]
        apart = one.event not in ledger.ancestors[other.event] and other.event not in ledger.ancestors[one.event]
        if apart and one.path == other.path == CARD:
            return False
        return not apart or not overlap(one, other) or same_literal(alone[left], alone[right])

    agree: dict[int, set[int]] = {index: set() for index in range(len(group))}
    for left, right in combinations(range(len(group)), 2):
        if together(left, right):
            agree[left].add(right)
            agree[right].add(left)
    result: list[tuple[Value, set[str], set[str]]] = []
    for clique in cliques(list(range(len(group))), agree):
        found = value([group[index] for index in clique])
        holders = {name for index in clique for name in group[index].originals}
        answers = answers_among(group[index] for index in clique)
        same = next((item for item in result if same_literal(item[0], found) and item[2] == answers), None)
        if same is None:
            result.append((found, holders, answers))
        else:
            same[1].update(holders)
    return [(value, holders) for value, holders, _ in result]


def before_aside(ledger: Ledger, target: str, path: Path, history: Collection[str]) -> set[str]:
    aside = aside_within(ledger, history)
    found: set[str] = set()
    for key in history:
        event = ledger.events[key]
        if event.text("operation") != "resolve" or legacy(event):
            continue
        for choice in choices_of(event):
            if choice.text("target") == target and related(field_path(choice), path):
                found |= set(choice.strings("set_aside")) & aside
    return found


def carried(ledger: Ledger, key: str) -> list[tuple[str, Path, str]]:
    found = []
    for target in sorted(ledger.events[key].child("before").data):
        for path in carried_paths(ledger, key, target):
            value = at(ledger.version(key, target, "after"), path)
            found.append((target, path, "" if is_missing(value) else json.dumps(literal_data(value), sort_keys=True)))
    return found


def one_letter(ledger: Ledger, options: list[Option]) -> list[Option]:
    found: list[tuple[list[tuple[str, Path, str]], Option]] = []
    for option in options:
        did = carried(ledger, option.events[0]) if option.events else []
        index = next(
            (
                number
                for number, (done, held) in enumerate(found)
                if option.events and held.events and done == did and ledger.twins(held.events[0], option.events[0])
            ),
            None,
        )
        if index is None:
            found.append((did, option))
            continue
        pair = [found[index][1], option]
        first, other = sorted(pair, key=lambda item: counting_order(ledger.events[item.events[0]], item.events[0]))
        aside = tuple(sorted(set(first.set_aside) & set(other.set_aside)))
        found[index] = (did, replace(first, set_aside=aside, also=(*first.also, *other.said_by)))
    return [option for _, option in found]


def question(ledger: Ledger, target: str, group: list[Write]) -> Choice:
    path = min((write.path for write in group), key=len)
    values = written_values(ledger, target, path, group)
    originals = {name for _, events in values for name in events} or {write.event for write in group}
    history = with_history(ledger, originals) | {write.event for write in group}
    shared = common_to(ledger, originals) - originals
    wrote = {
        key
        for key in (history - shared) & touching(ledger, target)
        if ledger.events[key].text("operation") != "resolve"
        and any(
            (related(write.path, path) and (write.path == CARD) == (path == CARD)) or (not path and write.path == CARD)
            for write in event_writes(ledger, key, target)
        )
    }
    settled = before_aside(ledger, target, path, ledger.events.keys())
    options = []
    for value, holders in values:
        kept = with_history(ledger, holders) if holders else set()
        options.append(Option(value, tuple(sorted(holders)), tuple(sorted((wrote - kept) | (settled - holders)))))
    removals = standing_removals(ledger, target, aside_within(ledger, ledger.events.keys())) if not path else set()
    removals = {name for name in removals if ledger.events[name].text("operation") != "resolve"}
    options.sort(key=lambda option: [(ledger.events[name].text("at"), name) for name in option.events])
    if path == CARD:
        options = one_letter(ledger, options)
    gone = wrote | settled
    before = Unresolved.MISSING
    if path != CARD:
        left = replayed(ledger, target, (history - gone) & touching(ledger, target))
        before = at(earlier(ledger, target, originals) if is_missing(left) else left, path)
    options = [option for option in options if option.events or not same_literal(option.value, before)]
    options.append(Option(before, (), tuple(sorted(gone)), as_before=True))
    options = [
        option if is_missing(option.value) else replace(option, set_aside=tuple(sorted({*option.set_aside, *removals} - {*option.events})))
        for option in options
    ]
    return Choice(target, path, tuple(zip(ascii_lowercase, options, strict=False)))


def obstacle(ledger: Ledger, option: Option, aside: frozenset[str]) -> str:
    dropped = {name for name in option.set_aside if is_answer(ledger.events[name])} - aside
    given = any(
        event.has("delegated") and event.text("delegated") in dropped and key not in dropped | aside for key, event in ledger.events.items()
    )
    if given:
        return "an answer that stays was given under an answer this would set aside"
    return ""


def option_words(value: Value) -> str:
    if isinstance(value, dict) and "option" in value:
        return f"of option {value['option']}"
    return "that removes it" if is_missing(value) else json.dumps(value, ensure_ascii=False)


def offered(ledger: Ledger, choice: Choice, aside: frozenset[str]) -> Choice:
    kept: list[Option] = []
    withheld: list[str] = []
    for _, option in choice.options:
        reason = obstacle(ledger, option, aside)
        if reason:
            named = "as before" if option.as_before else f"the value {option_words(option.value)}"
            withheld.append(f"{named}: {reason}")
        else:
            kept.append(option)
    require(kept, f"cannot resolve {choice.target}: no side can be taken: {'; '.join(withheld)}. {WAY_OUT}")
    return Choice(choice.target, choice.path, tuple(zip(ascii_lowercase, kept, strict=False)), tuple(withheld))


def carried_paths(ledger: Ledger, key: str, target: str) -> list[Path]:
    if not in_chain(ledger.events[key], target):
        return []
    before, after = ledger.version(key, target, "before"), ledger.version(key, target, "after")
    if is_missing(before) != is_missing(after):
        return [()]
    changes = reduced(changed_values(before, after))
    return sorted({lifted(path, before) for path, value in changes.items() if not (isinstance(value, dict) and not value)})


def written_over(ledger: Ledger, key: str, target: str, path: Path, dropped: set[str]) -> bool:
    return any(
        other != key
        and other not in dropped
        and key in ledger.ancestors[other]
        and any(write.path != CARD and write.changed and related(write.path, path) for write in event_writes(ledger, other, target))
        for other in touching(ledger, target)
    )


def standing_removals(ledger: Ledger, target: str, gone: set[str] | frozenset[str]) -> set[str]:
    writes = [write for key in touching(ledger, target) - gone for write in event_writes(ledger, key, target) if write.path == ()]
    returns = [write.event for write in writes if not removes(write)]
    return {
        write.event
        for write in writes
        if removes(write) and not any(write.event != other and write.event in ledger.ancestors[other] for other in returns)
    }


def follow_ups(ledger: Ledger, primary: list[Choice], tied: list[Choice], aside: frozenset[str]) -> list[Choice]:
    asked = [(choice.target, choice.path) for choice in [*primary, *tied]]
    found: dict[tuple[str, Path], dict[str, set[tuple[str, str]]]] = {}
    dropped_with: dict[str, set[str]] = {}
    for choice in primary:
        for name, option in choice.options:
            dropped = {key for key in option.set_aside if is_answer(ledger.events[key])} - aside
            for key in sorted(dropped):
                dropped_with.setdefault(key, set()).update(dropped)
                for target in sorted(ledger.events[key].child("before").data):
                    for path in carried_paths(ledger, key, target):
                        covered = any(entry == target and other != CARD and related(other, path) for entry, other in asked)
                        if not covered and not written_over(ledger, key, target, path, dropped | aside):
                            found.setdefault((target, path), {}).setdefault(key, set()).add((choice.id, name))
    result = []
    for (target, path), answers in sorted(found.items()):
        if standing_removals(ledger, target, set().union(aside, *(dropped_with[key] for key in answers))):
            continue
        history = with_history(ledger, answers) & touching(ledger, target)
        value = at(replayed(ledger, target, history), path)
        gone = set().union(*(dropped_with[key] for key in answers))
        back = at(replayed(ledger, target, history - gone), path)
        if same_literal(value, back):
            continue
        events = tuple(sorted(answers))
        options = (Option(value, events, (), stays=True), Option(back, (), events, as_before=True))
        when = tuple(sorted(set().union(*answers.values())))
        result.append(Choice(target, path, tuple(zip(ascii_lowercase, options, strict=False)), when=when))
    return result


def numbered(choices: Iterable[Choice], start: int) -> list[Choice]:
    return [replace(item, id=str(number)) for number, item in enumerate(choices, start)]


def following(choice: Choice, cards: Collection[Choice]) -> Choice:
    if choice.path == CARD:
        return choice
    holders = {name for _, option in choice.options for name in option.said_by}
    back = next((name for name, option in choice.options if option.as_before), None)
    for card in cards:
        if not holders <= {name for _, option in card.options for name in option.said_by}:
            continue
        tied = []
        for name, option in card.options:
            matches = [own for own, held in choice.options if set(held.said_by) & set(option.said_by)] or ([back] if back else [])
            if len(matches) != 1:
                break
            tied.append((card.id, name, matches[0]))
        else:
            return replace(choice, tied=tuple(tied))
    return choice


def open_choices(ledger: Ledger, targets: Collection[str], aside: frozenset[str]) -> list[Choice]:
    primary = []
    for target in sorted(targets):
        groups = competing(ledger, target, touching(ledger, target))
        primary.extend(offered(ledger, question(ledger, target, group), aside) for group in groups)
    cards = numbered((choice for choice in primary if choice.path == CARD), 1)
    fields = numbered((choice for choice in primary if choice.path != CARD), len(cards) + 1)
    fields = [following(choice, cards) for choice in fields]
    asked = [*cards, *(choice for choice in fields if not choice.tied)]
    tied = [choice for choice in fields if choice.tied]
    renamed = {choice.id: str(number) for number, choice in enumerate(asked, 1)}
    asked = [replace(choice, id=renamed[choice.id]) for choice in asked]
    later = numbered(follow_ups(ledger, asked, tied, aside), len(asked) + 1)
    tied = [
        replace(choice, id=str(number), tied=tuple((renamed[card], name, own) for card, name, own in choice.tied))
        for number, choice in enumerate(tied, len(asked) + len(later) + 1)
    ]
    return [*asked, *later, *tied]


def active(choices: list[Choice], chosen: Mapping[str, str]) -> list[Choice]:
    return [choice for choice in choices if not choice.when or any(chosen.get(name) == option for name, option in choice.when)]
