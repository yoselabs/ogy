"""Target-local ordering and independent bases carried by immutable events."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.history_events import require

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.v3.model import Record, Value


def chain_parents(events: Mapping[str, Record], event: Record, target: str) -> list[str]:
    """Ordering edges to unbased observations are outside the independent-content chain."""
    parents = []
    for edge in event.records("follows"):
        if edge.text("target") != target:
            continue
        key = edge.text("event")
        require(key in events, f"invalid follows reference {key} for {target}")
        if target in events[key].child("base").data:
            parents.append(key)
    return parents


def chain_shape(events: Mapping[str, Record], target: str) -> tuple[dict[str, Record], set[str], set[str], set[str]]:
    nodes = {key: event for key, event in events.items() if target in event.child("base").data}
    successors: dict[str, set[str]] = {}
    roots = set()
    for key, event in nodes.items():
        parents = chain_parents(events, event, target)
        require(len(parents) <= 1, f"history conflict: fork for {target}: multiple predecessors in {key}")
        if not parents:
            roots.add(key)
        for parent in parents:
            require(parent in nodes and parent != key, f"invalid follows reference {parent} for {target}")
            successors.setdefault(parent, set()).add(key)
    competing = {key for children in successors.values() if len(children) > 1 for key in children}
    return nodes, roots, nodes.keys() - successors.keys(), competing


def head(events: Mapping[str, Record], target: str) -> tuple[str, Value] | None:
    nodes, roots, heads, competing = chain_shape(events, target)
    if not nodes:
        return None
    require(not competing, f"history conflict: fork for {target}: multiple successors")
    require(len(heads) == len(roots) == 1, f"history conflict: fork for {target}: expected one chain head and root")
    key = next(iter(heads))
    visited = set()
    current = key
    while current not in visited:
        visited.add(current)
        parents = chain_parents(events, nodes[current], target)
        if not parents:
            break
        current = parents[0]
    require(visited == nodes.keys(), f"history conflict: fork for {target}: disconnected chain")
    return key, nodes[key].child("base").value(target)


def validate_chains(events: Mapping[str, Record], closure: dict[str, set[str]], *, forks: dict[str, tuple[str, ...]] | None = None) -> None:
    targets = {target for event in events.values() for target in event.child("base").data}
    for target in sorted(targets):
        if forks is None:
            head(events, target)
        else:
            _, roots, tips, competing = chain_shape(events, target)
            competing |= roots if len(roots) > 1 else set()
            competing |= tips if len(tips) > 1 else set()
            if competing:
                forks[target] = tuple(sorted({*forks.get(target, ()), *competing}))
        roots = [key for key, event in events.items() if target in event.child("base").data and not chain_parents(events, event, target)]
        for key, event in events.items():
            observes = event.text("operation") == "answer" and event.child("before").data.get(target) == event.child("after").data.get(
                target
            )
            if target in event.child("before").data and target not in event.child("base").data and not observes:
                require(all(root in closure[key] for root in roots), f"based target {target} is missing its base in {key}")
