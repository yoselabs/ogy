"""Events a resolve set aside: stored for ever, counted by nothing. A later choice on the same field replaces an earlier one."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.entries.qualified_ids import entry_keys
from ogy.events.history_chain import ancestry
from ogy.events.history_events import require
from ogy.events.history_writes import choices_of, chosen_option, field_path, legacy, related

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from ogy.entries.model import Record, Value


def order(events: Mapping[str, Record]) -> dict[str, list[str]]:
    """Each event to the events it follows or supersedes, on any target."""
    return {
        key: [edge.text("event") for name in ("follows", "supersedes") for edge in event.records(name)] for key, event in events.items()
    }


def set_aside(events: Mapping[str, Record]) -> frozenset[str]:
    """What the resolves in force set aside, latest first: an old resolve that a later one set aside decides nothing."""
    resolves = {key: event for key, event in events.items() if event.text("operation") == "resolve"}
    if not resolves:
        return frozenset()
    parents = order(events)
    history = {key: ancestry(parents, key) for key in resolves}
    aside: set[str] = set()
    decided: list[tuple[str, str, tuple[str, ...]]] = []  # (resolve, entry, field) of each choice already read
    for key in sorted(resolves, key=lambda name: (-len(history[name]), name)):
        if key in aside:
            continue
        if legacy(resolves[key]):
            aside.update(resolves[key].child("resolve").strings("discarded"))
            continue
        for choice in choices_of(resolves[key]):
            target, path = choice.text("target"), field_path(choice)
            if not any(key in history[later] and target == entry and related(path, other) for later, entry, other in decided):
                aside.update(choice.strings("set_aside"))
            decided.append((key, target, path))
    return frozenset(aside | replaced_by(events, aside))


def replaced_by(events: Mapping[str, Record], aside: set[str]) -> set[str]:
    """The answers the dropped ones had replaced: a card whose answer is dropped opens again, it does not fall back."""
    found: set[str] = set()
    pending = list(aside)
    while pending:
        event = events[pending.pop()]
        if event.text("operation") != "answer":
            continue
        decision = event.child("choice").text("decision")
        more = {item.text("event") for item in event.records("supersedes") if item.text("target") == decision} - found - aside
        found |= more
        pending += more
    return found


def restored(
    events: Mapping[str, Record], aside: frozenset[str], images: Callable[[str, str], dict[str, Value]]
) -> frozenset[tuple[str, tuple[str, str]]]:
    """(event, identity) of each removal now set aside: the content holds that identity again, so nothing retired it."""
    return frozenset((name, identity) for name, identity in put_back(events, images) if name in aside)


def set_aside_by(event: Record) -> set[str]:
    claim = event.child("resolve")
    return set(claim.strings("discarded")) | {name for choice in claim.records("choices") for name in choice.strings("set_aside")}


def put_back(events: Mapping[str, Record], images: Callable[[str, str], dict[str, Value]]) -> dict[tuple[str, tuple[str, str]], set[str]]:
    """(removal, identity) to each resolve that set the removal aside and left the identity in place: its content had it again from
    there on, whatever a later settlement chose."""
    found: dict[tuple[str, tuple[str, str]], set[str]] = {}
    for key, event in events.items():
        if event.text("operation") != "resolve":
            continue
        for address, ref in event.child("after").data.items():
            if isinstance(ref, str):
                for identity in entry_keys(address, images(address, ref)):
                    for name in set_aside_by(event):
                        found.setdefault((name, identity), set()).add(key)
    return found


def had_again(events: Mapping[str, Record], closure: Mapping[str, set[str]], resolves: set[str], event: str) -> bool:
    """Whether `event` saw a settlement that put the identity back, and none after it that set that settlement aside."""
    return any(
        event in closure[name]
        and not any(
            later != name and later in closure[name] and event in closure[later] and name in set_aside_by(events[later])
            for later in closure
            if later in events and events[later].text("operation") == "resolve"
        )
        for name in resolves
    )


def validate_resolves(events: Mapping[str, Record], ancestors: Mapping[str, frozenset[str]]) -> None:
    """A resolve keeps and sets aside only what it had seen."""
    parents = order(events)
    for key, event in events.items():
        if event.text("operation") != "resolve":
            continue
        claim = event.child("resolve")
        if legacy(event):
            keep, tips, discarded = claim.text("keep"), claim.strings("tips"), set(claim.strings("discarded"))
            require(set(tips) | discarded <= events.keys(), f"resolve {key} names an event that is not in the history")
            kept = ancestry(parents, keep)
            lost = {name for tip in tips if tip != keep for name in ancestry(parents, tip)} - kept
            require(discarded <= lost, f"resolve {key} sets aside events that are not on a discarded line")
            continue
        seen = ancestors[key] - {key}
        for choice in choices_of(event):
            named = set(choice.strings("set_aside"))
            named |= {name for option in choice.records("shown") for name in option.strings("events")}
            require(named <= seen, f"resolve {key} chooses about events it had not seen")
            require(bool(chosen_option(choice).text("id")), f"resolve {key} chose no option it showed")
