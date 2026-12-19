"""Stored history never changes; a move event names the entry's new address and every reader sees the old address as the new one."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.fingerprints import fingerprint
from ogy.model import Record, Value, record_data, same_literal

if TYPE_CHECKING:
    from collections.abc import Mapping

UNTOUCHED = frozenset({"from", "binding"})  # the moved-from address and the seal stay as written; validation reads the stored form


def move_aliases(events: Mapping[str, Record]) -> dict[str, str]:
    """Old address -> where it ended up, composed across later moves; empty when nothing was ever moved."""
    direct = {event.text("from"): next(iter(event.child("before").data)) for event in events.values() if event.text("operation") == "move"}
    final: dict[str, str] = {}
    for origin, first in direct.items():
        seen, target = {origin}, first
        while target in direct and target not in seen:
            seen.add(target)
            target = direct[target]
        final[origin] = target
    return final


def rewritten_content(events: Mapping[str, Record]) -> dict[str, str]:
    """Fingerprints of entry contents a move rewrote (the renamed entries and their citers), old -> new."""
    return {
        old: str(new) for event in events.values() if event.text("operation") == "move" for old, new in event.child("content").data.items()
    }


def moved_address(text: str, aliases: Mapping[str, str]) -> str:
    head, hash_, rest = text.partition("#")
    return f"{aliases[head]}{hash_}{rest}" if head in aliases else text


def follow_mapping(value: dict[str, Value], aliases: Mapping[str, str]) -> dict[str, Value]:
    result = {moved_address(key, aliases): follow(child, aliases) for key, child in value.items()}
    kind, identity = value.get("kind"), value.get("id")
    if isinstance(kind, str) and isinstance(identity, str) and (new := aliases.get(f"{kind}/{identity}")):
        result["id"] = new.partition("/")[2]
    return result


def follow(value: Value, aliases: Mapping[str, str]) -> Value:
    """The same data with every exact citation of an old address (a key, a value, or an id beside its kind) renamed."""
    if isinstance(value, str):
        return moved_address(value, aliases)
    if isinstance(value, list):
        return [follow(item, aliases) for item in value]
    return follow_mapping(value, aliases) if isinstance(value, dict) else value


def followed_content(content: Mapping[str, Record], aliases: Mapping[str, str]) -> tuple[dict[str, Record], dict[str, str]]:
    result: dict[str, Record] = {}
    keys: dict[str, str] = {}
    for key, entry in content.items():
        data = record_data(entry)
        moved = follow_mapping(data, aliases)
        if same_literal(moved, data):
            result[key] = entry
            continue
        keys[key] = fingerprint(moved)
        result[keys[key]] = Record(moved, readonly=True)
    return result, keys


def followed_event(data: dict[str, Value], aliases: Mapping[str, str], keys: Mapping[str, str]) -> dict[str, Value]:
    moved: dict[str, Value] = {name: value if name in UNTOUCHED else follow(value, aliases) for name, value in data.items()}
    for side in ("before", "after"):
        refs = moved[side]
        if isinstance(refs, dict):
            moved[side] = {address: keys.get(ref, ref) if isinstance(ref, str) else ref for address, ref in refs.items()}
    members = moved.get("area_members")
    if isinstance(members, dict):
        resorted: dict[str, Value] = {}
        for area, decisions in members.items():
            resorted[area] = (
                [*sorted({str(item) for item in decisions})] if isinstance(decisions, list) else decisions
            )  # kept sorted and unique
        moved["area_members"] = resorted
    return moved


def followed(events: Mapping[str, Record], content: Mapping[str, Record]) -> tuple[Mapping[str, Record], Mapping[str, Record]]:
    """The history as readers see it: the stored one, with moves applied. Identical objects when there is no move."""
    aliases = move_aliases(events)
    if not aliases:
        return events, content
    seen_content, keys = followed_content(content, aliases)
    keys = {**rewritten_content(events), **keys}
    seen_events = {}
    for key, event in events.items():
        data = record_data(event)
        moved = followed_event(data, aliases, keys)
        seen_events[key] = event if same_literal(moved, data) else Record(moved, readonly=True)
    return seen_events, seen_content
