"""The one judge of whether two answers are one answer given twice (decision/same-answer-twice). The merge rules, the answers in
force, a creation given twice and the look at main all compare `same_answer`; each says only how to read a version."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.entries.field_fills import bind_options
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Record, literal_data, record_data, same_literal
from ogy.entries.values import Unresolved, Value, at, is_missing

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping

    from ogy.entries.fields import Path

type Read = Callable[[str, str], Mapping[str, Value] | None]  # (entry address, fingerprint) -> that version, if readable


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


def version(refs: Record, address: str, read: Read) -> Value:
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


def chosen(event: Record, read: Read) -> Record:
    """The option the answer chose, on the card as its author was shown it."""
    shown = version(event.child("before"), event.child("choice").text("decision"), read)
    return bound_option(event, Record(shown) if isinstance(shown, dict) else None)


def replaced(event: Record, events: Mapping[str, Record]) -> list[Record]:
    """The answers in force this one replaced on its own card."""
    card = event.child("choice").text("decision")
    named = sorted(edge.text("event") for edge in event.records("supersedes") if edge.text("target") == card)
    return [events[key] for key in named if key in events and events[key].text("condition") != "pending"]


def displaced(event: Record, read: Read, events: Mapping[str, Record]) -> dict[tuple[str, Path], Value]:
    """For each field the chosen option sets, the value the answer wrote over. An answer that only confirms what the one before
    it had set wrote over what that one did: without this a repeated confirmation would hide what each first replaced."""
    if event.text("condition") == "pending":
        return {}  # a postponement writes over nothing
    earlier = [displaced(other, read, events) for other in replaced(event, events)]
    found: dict[tuple[str, Path], Value] = {}
    sets = record_data(chosen(event, read)).get("sets")
    for address, patch in (sets if isinstance(sets, dict) else {}).items():
        old = version(event.child("before"), address, read)
        for path in leaves(patch):
            value, wrote = held(old, path), at(patch, path)
            if wrote is None if is_missing(value) else same_literal(value, wrote):
                value = next((other[address, path] for other in earlier if (address, path) in other), value)
            found[address, path] = value
    return found


def same_answer(event: Record, read: Read, events: Mapping[str, Record]) -> str:
    """Equal for two answers that are one answer given twice: the card, the option, its fills and date, the option itself as
    each person was shown it, and what each wrote over."""
    card = event.child("choice").text("decision")
    shown = version(event.child("before"), card, read)
    unread = shown if isinstance(shown, str) else ""
    over: list[Value] = [
        {"at": [address, *path], "held": {} if is_missing(value) else {"value": literal_data(value)}}
        for (address, path), value in sorted(displaced(event, read, events).items())
    ]
    given = literal_data(card_value(event))
    return fingerprint([card, event.text("condition"), given, unread, literal_data(record_data(chosen(event, read))), over])


def counting_order(event: Record, key: str) -> tuple[bool, str, str]:
    """Which of one answer given twice is the counted one: a person's before an agent's, then the oldest."""
    return event.text("by") != "owner", event.text("at"), key
