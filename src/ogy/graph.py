"""`context` and `impact`: what an entry is connected to, through typed links and parts."""

import dataclasses
from collections import deque
from dataclasses import dataclass
from typing import TYPE_CHECKING

from ogy.links import link_items, resolve
from ogy.marks import Reach, reach
from ogy.prose import named_in_text
from ogy.seen import shown_print
from ogy.termuse import users
lazy from ogy.snapshot import Snapshot

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from ogy.model import Address, Entry

PARENT = "of"  # the edge from a part to its parent
TEXT = "text"  # the edge from an entry to one its sentences name by address (decision software/writes/decision/named-entries-are-links)


@dataclass(frozen=True)
class Edge:
    field: str
    address: Address


def links_of(snapshot: Snapshot, address: Address) -> list[Edge]:
    """Resolving links out of an entry, plus the edge to its parent when it is a part."""
    edges: list[Edge] = []
    for item in link_items(snapshot.ontology, snapshot.entries[address]):
        target = resolve(snapshot.ontology, snapshot.entries, address, item).target
        if target is not None:
            edges.append(Edge(item.field, target))
    parent = address.parent()
    if parent is not None and parent in snapshot.entries:
        edges.append(Edge(PARENT, parent))
    return edges


def incoming(snapshot: Snapshot) -> dict[Address, list[Edge]]:
    """For each entry, the entries whose links (or part edge) point at it. Built once per snapshot (a brief asks for it once per entry):
    the caller reads the map and never changes it."""
    if snapshot._incoming is not None:  # noqa: SLF001 -- the snapshot's own memo, kept beside its other ones
        return snapshot._incoming  # type: ignore[return-value]  # noqa: SLF001
    found: dict[Address, list[Edge]] = {address: [] for address in snapshot.entries}
    for address in snapshot.entries:
        for edge in links_of(snapshot, address):
            found[edge.address].append(Edge(edge.field, address))
    snapshot._incoming = found  # noqa: SLF001
    return found


def closure(start: Address, step: Callable[[Address], Iterable[Address]]) -> set[Address]:
    seen: set[Address] = set()
    queue = deque([start])
    while queue:
        for nxt in step(queue.popleft()):
            if nxt not in seen and nxt != start:
                seen.add(nxt)
                queue.append(nxt)
    return seen


@dataclass(frozen=True)
class Impact:
    """`reaches`: everything the entry's links lead to, transitively. `reached_by`: everything that leads to it. `names` and
    `named_by`: the entries its sentences name by address and those whose sentences name it (`ogy.prose`); `used_by`: for a
    term, the entries whose sentences say its word (`ogy.termuse`). `marks`: what a change here marks, decided by `ogy.marks`, the one
    function that also makes the work (`reached_by` is the closure below it: what leads to it, marked or not)."""

    address: Address
    reaches: frozenset[Address]
    reached_by: frozenset[Address]
    names: frozenset[Address] = frozenset()
    named_by: frozenset[Address] = frozenset()
    used_by: frozenset[Address] = frozenset()
    marks: Reach | None = None
    hand: bool = False  # the entry is tracked: a change to it is a hand item


def impact(snapshot: Snapshot, address: Address) -> Impact:
    back = incoming(snapshot)
    reaches = closure(address, lambda at: (edge.address for edge in links_of(snapshot, at)))
    reached_by = closure(address, lambda at: (edge.address for edge in back[at]))
    text = named_in_text(snapshot)
    named_by = frozenset(at for at, targets in text.items() if address in targets)
    used_by = frozenset(users(snapshot, address))
    found = Impact(address, frozenset(reaches), frozenset(reached_by), frozenset(text.get(address, [])), named_by, used_by)
    return dataclasses.replace(found, marks=reach(snapshot, address), hand=snapshot.tracked(address))


@dataclass(frozen=True)
class Context:
    """What an agent reads before changing one entry."""

    entry: Entry
    fingerprint: str
    parents: tuple[Address, ...]
    parts: tuple[Address, ...]
    links: tuple[Edge, ...]
    referenced_by: tuple[Edge, ...]
    used_by: tuple[Address, ...] = ()  # a term: the entries whose sentences say its word (`ogy.termuse`)


def context(snapshot: Snapshot, address: Address) -> Context:
    parents: list[Address] = []
    at = address.parent()
    while at is not None and at in snapshot.entries:
        parents.append(at)
        at = at.parent()
    back = incoming(snapshot)
    parts = tuple(sorted(edge.address for edge in back[address] if edge.field == PARENT))
    text = named_in_text(snapshot)  # an address in a sentence is a link of its own field, `text`
    referenced = (
        *(edge for edge in back[address] if edge.field != PARENT),
        *(Edge(TEXT, at) for at, targets in sorted(text.items()) if address in targets),
    )
    links = (*(edge for edge in links_of(snapshot, address) if edge.field != PARENT), *(Edge(TEXT, at) for at in text.get(address, [])))
    found = (snapshot.entries[address], shown_print(snapshot, address), tuple(parents), parts, links, referenced)
    return Context(*found, tuple(users(snapshot, address)))
