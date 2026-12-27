"""The one judge of whether two answers are one answer given twice (decision/same-answer-twice). The merge rules, the answers in
force, a creation given twice and the look at main all ask `given_twice`; each says only which answers a side gave and how to
read a version."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.entries.field_fills import bind_options
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Record, literal_data, record_data
from ogy.entries.values import Unresolved, Value, at, is_missing

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Iterator, Mapping, Sequence

    from ogy.entries.fields import Path

type ReadVersion = Callable[[str, str], Mapping[str, Value] | None]  # (entry address, fingerprint) -> that version, if readable


def card_value(event: Record) -> Value:
    choice = event.child("choice")
    fills = choice.value("fills")
    value: dict[str, Value] = {"option": choice.text("option"), "fills": fills if isinstance(fills, dict) else {}}
    if event.has("until"):  # two postponements differ by their date, with or without a leaning
        value["until"] = event.value("until")
    return value


def bound_option(event: Record, decision: Record | None) -> Record:
    """The option the answer chose on `decision`, its fills bound; empty when there is none to read."""
    choice = event.child("choice")
    if decision is None:
        return Record({})
    options = bind_options(decision, record_data(choice.child("fills")))
    return next((option for option in options if option.text("id") == choice.text("option")), Record({}))


def version(refs: Record, address: str, read: ReadVersion) -> Value:
    """The entry `refs` names at `address`: missing where there was none, and its fingerprint where it cannot be read, so
    that only the very same version is equal to it."""
    ref = refs.value(address)
    if not isinstance(ref, str):
        return Unresolved.MISSING
    entry = read(address, ref)
    return ref if entry is None else dict(entry)


def held(entry: Value, path: Path) -> Value:
    return entry if isinstance(entry, str) else at(entry, path)


def leaves(patch: Value, path: Path = ()) -> Iterator[Path]:
    """Each field an option sets."""
    if isinstance(patch, dict) and patch:
        for name, value in patch.items():
            yield from leaves(value, (*path, name))
    else:
        yield path


def displaced(event: Record, option: Record, read: ReadVersion) -> list[Value]:
    """What the answer wrote over: the value before it of each field its option sets."""
    if event.text("condition") == "pending":
        return []  # a postponement writes over nothing
    found: list[Value] = []
    sets = record_data(option).get("sets")
    for address, patch in sorted((sets if isinstance(sets, dict) else {}).items()):
        old = version(event.child("before"), address, read)
        for path in sorted(leaves(patch)):
            value = held(old, path)
            found.append({"at": [address, *path], "held": {} if is_missing(value) else {"value": literal_data(value)}})
    return found


def same_answer(event: Record, read: ReadVersion) -> str:
    """Equal where two answers say the same: the card, the option, its fills and date, the option itself as each person was
    shown it, and what each wrote over."""
    card = event.child("choice").text("decision")
    shown = version(event.child("before"), card, read)
    option = bound_option(event, Record(shown) if isinstance(shown, dict) else None)
    unread = shown if isinstance(shown, str) else ""
    given = literal_data(card_value(event))
    over = displaced(event, option, read)
    return fingerprint([card, event.text("condition"), given, unread, literal_data(record_data(option)), over])


def given_twice(one: Sequence[Record], other: Sequence[Record], read: ReadVersion) -> bool:
    """The one rule (decision/same-answer-twice). `one` and `other` are every answer each side gave one card since the version
    both started from: it is one answer given twice only when each gave exactly one, and the two say the same. A side that
    went back and forth is asked about."""
    return len(one) == 1 and len(other) == 1 and same_answer(one[0], read) == same_answer(other[0], read)


def twins(first: str, other: str, events: Mapping[str, Record], ancestors: Mapping[str, Collection[str]], read: ReadVersion) -> bool:
    """`given_twice` for two stored answers: made apart, each the only answer to the card on its side of the history."""
    if first == other or first in ancestors[other] or other in ancestors[first]:
        return False
    card = events[first].child("choice").text("decision")

    def side(mine: str, theirs: str) -> list[Record]:
        return [
            event
            for key, event in events.items()
            if event.text("operation") == "answer"
            and event.child("choice").text("decision") == card
            and (key == mine or ((key in ancestors[mine] or mine in ancestors[key]) and key not in ancestors[theirs]))
            and theirs not in ancestors[key]
        ]

    return given_twice(side(first, other), side(other, first), read)


def grouped(keys: Sequence[str], alike: Callable[[str, str], bool]) -> list[list[str]]:
    """`keys` in groups of one answer given twice (three people make one group), whatever order they come in."""
    groups: list[list[str]] = []
    for key in keys:
        joined = [group for group in groups if any(alike(member, key) for member in group)]
        groups = [group for group in groups if group not in joined]
        groups.append([*(member for group in joined for member in group), key])
    return groups


def counting_order(event: Record, key: str) -> tuple[bool, str, str]:
    """Which of one answer given twice is the counted one: a person's before an agent's, then the oldest."""
    return event.text("by") != "owner", event.text("at"), key
