"""The events by what they touch, and the order they put each other in."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import TYPE_CHECKING

from ogy.entries.directed_graph import cyclic_components, reachable
from ogy.entries.identities import collision_key
from ogy.entries.model import Record, Value, record_data
from ogy.events.history_events import read_event, references, require

if TYPE_CHECKING:
    from collections.abc import Container, Mapping


@dataclass(frozen=True)
class IndexedEvent:
    record: Record
    before: dict[str, Value]
    after: dict[str, Value]
    supersedes: tuple[Record, ...]


@dataclass(frozen=True)
class HistoryIndex:
    events: dict[str, IndexedEvent] = field(default_factory=dict)
    participants: dict[str, set[str]] = field(default_factory=dict)
    producers: dict[tuple[str, str], set[str]] = field(default_factory=dict)
    consumers: dict[tuple[str, str], set[str]] = field(default_factory=dict)


def index_history(events: Mapping[str, Record], stored: Mapping[str, Record], unread: Container[str]) -> HistoryIndex:
    """`events` as readers see them; `stored` as written, of which those in `unread` have not passed `read_event` yet."""
    index = HistoryIndex()
    identities: set[str] = set()
    for key, event in events.items():
        identity = collision_key(key)
        require(identity not in identities, f"event file identity collision: {key}")
        identities.add(identity)
        data = record_data(event)
        if key in unread:
            read_event(key, record_data(stored[key]))  # sealed as written, before moves are applied
        before, after = references(data["before"]), references(data["after"])
        raw = data.get("supersedes", [])
        supersedes = tuple(Record(item) for item in raw if isinstance(item, dict)) if isinstance(raw, list) else ()
        index.events[key] = IndexedEvent(event, before, after, supersedes)
        for target in before:
            index.participants.setdefault(target, set()).add(key)
            a, b = before[target], after[target]
            if a == b:
                continue
            if isinstance(a, str):
                index.consumers.setdefault((target, a), set()).add(key)
            if isinstance(b, str):
                index.producers.setdefault((target, b), set()).add(key)
    return index


def explicit_edges(index: HistoryIndex) -> dict[str, set[str]]:
    edges: dict[str, set[str]] = {key: set() for key in index.events}
    for key in edges:
        for item in index.events[key].record.records("follows"):
            prior, target = item.text("event"), item.text("target")
            require(prior in edges, f"dangling follows reference {prior} for {target}")
            require(target in index.events[prior].before, "followed target is outside the earlier event")
            edges[prior].add(key)
        for item in index.events[key].supersedes:
            prior, target = item.text("event"), item.text("target")
            require(prior in edges, f"dangling supersedes reference {prior} for {target}")
            require(target in index.events[prior].before, "superseded target is outside the earlier event")
            require(target in index.events[key].before, "supersedes target is outside this event")
            edges[prior].add(key)
    return edges


def precedence(index: HistoryIndex) -> dict[str, set[str]]:
    edges = explicit_edges(index)
    require(not cyclic_components(edges), "history precedence cycle")
    explicit = {key: reachable({key}, edges) for key in edges}
    for match in index.producers.keys() & index.consumers.keys():
        producers, consumers = index.producers[match], index.consumers[match]
        # A fingerprint names content, not its occurrence. A repeated baseline cannot order a fork.
        if len(producers) != 1 or len(consumers) != 1:
            continue
        left, right = next(iter(producers)), next(iter(consumers))
        if right in explicit[left] or left in explicit[right]:
            continue
        edges[left].add(right)
    return edges


def closure_of(index: HistoryIndex) -> dict[str, set[str]]:
    """Each event with everything that follows it."""
    edges = precedence(index)
    require(not cyclic_components(edges), "history conflict: ambiguous before/after fork cycle")
    return {key: reachable({key}, edges) for key in edges}


def invert(closure: Mapping[str, set[str]]) -> Mapping[str, frozenset[str]]:
    found: dict[str, set[str]] = {key: set() for key in closure}
    for earlier, later in closure.items():
        for key in later:
            found[key].add(earlier)
    return MappingProxyType({key: frozenset(value) for key, value in found.items()})
