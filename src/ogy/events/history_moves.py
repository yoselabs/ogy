"""Stored history never changes; a move event names the entry's new address and every reader sees the old address as the new one."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Record, Value, literal_data, record_data, same_literal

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
    """Fingerprints of entry contents a move or a withdrawal rewrote (renamed entries, citers, a question freed of a rule), old -> new."""
    return chained({old: str(new) for event in events.values() for old, new in event.child("content").data.items()})


def chained(direct: Mapping[str, str]) -> dict[str, str]:
    """Each fingerprint mapped to where its chain ends: a form rewritten again by a later withdrawal leads on to the last one."""
    final: dict[str, str] = {}
    for old, first in direct.items():
        seen, end = {old}, first
        while end in direct and end not in seen:
            seen.add(end)
            end = direct[end]
        final[old] = end
    return final


def withdrawn_with_content(events: Mapping[str, Record]) -> frozenset[str]:
    """Addresses a withdrawal that names its question took out: the answer to that question carries on without them."""
    return frozenset(
        address
        for event in events.values()
        if event.text("operation") == "remove" and event.child("content").data
        for address in event.child("before").data
    )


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


def followed_entries(entries: Mapping[str, Record], events: Mapping[str, Record]) -> dict[str, Record]:
    """Each live entry that still cites a renamed one by its old id, read with the new id: one branch wrote the citation while
    another renamed, and a clean merge keeps both. The file stays as written until the entry is next saved."""
    aliases = {old: new for old, new in move_aliases(events).items() if old not in entries and new in entries}
    found: dict[str, Record] = {}
    for address, entry in entries.items() if aliases else ():
        data = record_data(entry)
        moved = follow_mapping(data, aliases)
        if not same_literal(moved, data):
            found[address] = Record(moved, readonly=True)
    return found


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


def rebased(event: dict[str, Value], rewritten: Mapping[str, str], content: Mapping[str, Record]) -> dict[str, Value]:
    """The event with each independent base that a withdrawal rewrote read in its new form (when that form is retained)."""
    bases = event.get("base")
    if not isinstance(bases, dict):
        return event
    result: dict[str, Value] = {}
    for target, value in bases.items():
        new = rewritten.get(fingerprint(value)) if isinstance(value, dict) else None
        result[target] = literal_data(record_data(content[new])) if new in content else value
    return {**event, "base": result}


def followed(events: Mapping[str, Record], content: Mapping[str, Record]) -> tuple[Mapping[str, Record], Mapping[str, Record]]:
    """The history as readers see it: the stored one, with moves applied. Identical objects when there is no move."""
    aliases = move_aliases(events)
    if not aliases and not rewritten_content(events):
        return events, content
    seen_content, keys = followed_content(content, aliases)
    rewritten = rewritten_content(events)
    keys = chained({**rewritten, **keys})
    seen_content = {key: entry for key, entry in seen_content.items() if key not in keys or key in keys.values()}  # cite the new form
    seen_events = {}
    for key, event in events.items():
        data = record_data(event)
        moved = rebased(followed_event(data, aliases, keys), rewritten, seen_content)
        seen_events[key] = event if same_literal(moved, data) else Record(moved, readonly=True)
    return seen_events, seen_content
