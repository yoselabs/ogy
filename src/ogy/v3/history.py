"""Retained event accounts and immutable entry content, without effective projection."""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations
from typing import TYPE_CHECKING, cast

import any_yaml

from ogy.v3.directed_graph import cyclic_components, reachable
from ogy.v3.fingerprints import fingerprint
from ogy.v3.history_events import content_key, read_event, references, require
from ogy.v3.model import Record, Value, record_data, same_literal, validate_entry

if TYPE_CHECKING:
    from pathlib import Path


@dataclass(frozen=True)
class History:
    events: dict[str, Record] = field(default_factory=dict)
    content: dict[str, Record] = field(default_factory=dict)

    def resolve(self, address: str, ref: str, entries: dict[str, Record]) -> dict[str, Value]:
        live = entries.get(address)
        if live is not None and fingerprint(record_data(live)) == ref:
            return record_data(live)
        saved = self.content.get(ref)
        if saved is not None and saved.address == address:
            return record_data(saved)
        message = f"dangling history reference {address} at {ref}"
        raise ValueError(message)

    def data(self) -> Value:
        return {
            "events": {key: record_data(event) for key, event in self.events.items()},
            "content": {key: record_data(entry) for key, entry in self.content.items()},
        }


def read_content(key: str, value: Value) -> Record:
    entry = validate_entry(value)
    require(content_key(key) and fingerprint(record_data(entry)) == key, f"content filename does not match fingerprint: {key}")
    return Record(record_data(entry), readonly=True)


def decode_history(files: dict[Path, bytes], root: Path) -> History:
    events: dict[str, Record] = {}
    content: dict[str, Record] = {}
    for path, raw in files.items():
        relative = path.relative_to(root)
        require(len(relative.parts) == 3 and relative.parts[1] in {"events", "content"}, f"invalid history path: {relative}")
        value = cast("Value", any_yaml.load_plain(raw.decode("utf-8")))
        key = path.stem
        if relative.parts[1] == "events":
            events[key] = read_event(key, value)
        else:
            content[key] = read_content(key, value)
    return History(events, content)


def explicit_edges(history: History) -> dict[str, set[str]]:
    edges: dict[str, set[str]] = {key: set() for key in history.events}
    for key in edges:
        for item in history.events[key].records("supersedes"):
            prior, target = item.text("event"), item.text("target")
            require(prior in edges, f"dangling supersedes reference {prior} for {target}")
            require(target in references(history.events[prior].value("before")), "superseded target is outside the earlier event")
            edges[prior].add(key)
    return edges


def precedence(history: History) -> dict[str, set[str]]:
    edges = explicit_edges(history)
    require(not cyclic_components(edges), "history precedence cycle")
    explicit = {key: reachable({key}, edges) for key in edges}
    for left, right in combinations(edges, 2):
        if right in explicit[left] or left in explicit[right]:
            continue
        a, b = history.events[left], history.events[right]
        for target in references(a.value("before")).keys() & references(b.value("before")).keys():
            ab, aa = references(a.value("before"))[target], references(a.value("after"))[target]
            bb, ba = references(b.value("before"))[target], references(b.value("after"))[target]
            # Equal no-op accounts cannot establish order; neither can absence on both sides.
            if aa is not None and aa == bb and (ab != aa or bb != ba):
                edges[left].add(right)
            if ba is not None and ba == ab and (bb != ba or ab != aa):
                edges[right].add(left)
    return edges


def validate_history(history: History, entries: dict[str, Record]) -> None:
    used = set()
    targets = set()
    for key, event in history.events.items():
        read_event(key, record_data(event))
        for side in ("before", "after"):
            for address, ref in references(event.value(side)).items():
                targets.add(address)
                if isinstance(ref, str):
                    history.resolve(address, ref, entries)
                    used.add(ref)
        if event.text("operation") == "answer":
            validate_choice(history, event, entries)
        for item in event.records("supersedes"):
            require(item.text("event") in history.events, f"dangling supersedes reference {item.text('event')}")
            require(item.text("target") in references(event.value("before")), "supersedes target is outside this event")
    for key, entry in history.content.items():
        read_content(key, record_data(entry))
    require(history.content.keys() <= used, "orphan history content file")
    edges = precedence(history)
    require(not cyclic_components(edges), "history conflict: ambiguous before/after cycle")
    closure = {key: reachable({key}, edges) for key in edges}
    for target in sorted(targets):
        participants = [key for key, event in history.events.items() if target in references(event.value("before"))]
        for left, right in combinations(participants, 2):
            require(
                right in closure[left] or left in closure[right],
                f"history conflict for {target}: {left} and {right} need explicit supersession",
            )


def validate_choice(history: History, event: Record, entries: dict[str, Record]) -> None:
    choice = event.child("choice")
    decision = choice.text("decision")
    ref = references(event.value("before")).get(decision)
    require(isinstance(ref, str), "answer choice requires its retained decision baseline")
    if isinstance(ref, str):
        baseline = Record(history.resolve(decision, ref, entries))
        require(
            sum(option.text("id") == choice.text("option") for option in baseline.options()) == 1,
            "dangling answer choice option",
        )


def extend_history(history: History, events: dict[str, Value], content: dict[str, Value]) -> History:
    require(isinstance(events, dict) and isinstance(content, dict), "history imports require event and content mappings")
    require(all(isinstance(key, str) for records in (events, content) for key in records), "history import keys must be text")
    merged_events, merged_content = dict(history.events), dict(history.content)
    for key, value in events.items():
        event = read_event(key, value)
        require(
            key not in merged_events or same_literal(record_data(merged_events[key]), record_data(event)),
            f"immutable event conflict: {key}",
        )
        merged_events[key] = event
    for key, value in content.items():
        entry = read_content(key, value)
        require(
            key not in merged_content or same_literal(record_data(merged_content[key]), record_data(entry)),
            f"immutable content conflict: {key}",
        )
        merged_content[key] = entry
    return History(merged_events, merged_content)
