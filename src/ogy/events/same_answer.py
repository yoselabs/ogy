from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.entries.field_fills import bind_options
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Record, literal_data, record_data
from ogy.entries.values import Unresolved, Value, at, is_missing

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Iterator, Mapping, Sequence

    from ogy.entries.fields import Path

type ReadVersion = Callable[[str, str], Mapping[str, Value] | None]


def card_value(event: Record) -> Value:
    choice = event.child("choice")
    fills = choice.value("fills")
    value: dict[str, Value] = {"option": choice.text("option"), "fills": fills if isinstance(fills, dict) else {}}
    if event.has("until"):
        value["until"] = event.value("until")
    return value


def bound_option(event: Record, decision: Record | None) -> Record:
    choice = event.child("choice")
    if decision is None:
        return Record({})
    options = bind_options(decision, record_data(choice.child("fills")))
    return next((option for option in options if option.text("id") == choice.text("option")), Record({}))


def version(refs: Record, address: str, read: ReadVersion) -> Value:
    ref = refs.value(address)
    if not isinstance(ref, str):
        return Unresolved.MISSING
    entry = read(address, ref)
    return ref if entry is None else dict(entry)


def held(entry: Value, path: Path) -> Value:
    return entry if isinstance(entry, str) else at(entry, path)


def leaves(patch: Value, path: Path = ()) -> Iterator[Path]:
    if isinstance(patch, dict) and patch:
        for name, value in patch.items():
            yield from leaves(value, (*path, name))
    else:
        yield path


def displaced(event: Record, option: Record, read: ReadVersion) -> list[Value]:
    if event.text("condition") == "pending":
        return []
    found: list[Value] = []
    sets = record_data(option).get("sets")
    for address, patch in sorted((sets if isinstance(sets, dict) else {}).items()):
        old = version(event.child("before"), address, read)
        for path in sorted(leaves(patch)):
            value = held(old, path)
            found.append({"at": [address, *path], "held": {} if is_missing(value) else {"value": literal_data(value)}})
    return found


def same_answer(event: Record, read: ReadVersion) -> str:
    card = event.child("choice").text("decision")
    shown = version(event.child("before"), card, read)
    option = bound_option(event, Record(shown) if isinstance(shown, dict) else None)
    unread = shown if isinstance(shown, str) else ""
    given = literal_data(card_value(event))
    over = displaced(event, option, read)
    return fingerprint([card, event.text("condition"), given, unread, literal_data(record_data(option)), over])


def given_twice(one: Sequence[Record], other: Sequence[Record], read: ReadVersion) -> bool:
    return len(one) == 1 and len(other) == 1 and same_answer(one[0], read) == same_answer(other[0], read)


def twins(first: str, other: str, events: Mapping[str, Record], ancestors: Mapping[str, Collection[str]], read: ReadVersion) -> bool:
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
    groups: list[list[str]] = []
    for key in keys:
        joined = [group for group in groups if any(alike(member, key) for member in group)]
        groups = [group for group in groups if group not in joined]
        groups.append([*(member for group in joined for member in group), key])
    return groups


def counting_order(event: Record, key: str) -> tuple[bool, str, str]:
    return event.text("by") != "owner", event.text("at"), key
