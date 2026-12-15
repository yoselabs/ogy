"""Target-local ordering and independent bases carried by immutable events."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.history_events import require

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.v3.model import Record, Value


def head(events: Mapping[str, Record], target: str) -> tuple[str, Value] | None:
    nodes = {key: event for key, event in events.items() if target in event.child("base").data}
    if not nodes:
        return None
    followed = set()
    roots = []
    for key, event in nodes.items():
        parents = [edge.text("event") for edge in event.records("follows") if edge.text("target") == target]
        require(len(parents) <= 1, f"history conflict: fork for {target}: multiple predecessors in {key}")
        if not parents:
            roots.append(key)
        for parent in parents:
            require(parent in nodes and parent != key, f"invalid follows reference {parent} for {target}")
            require(parent not in followed, f"history conflict: fork for {target}: multiple successors of {parent}")
            followed.add(parent)
    heads = nodes.keys() - followed
    require(len(heads) == len(roots) == 1, f"history conflict: fork for {target}: expected one chain head and root")
    key = next(iter(heads))
    visited = set()
    current = key
    while current not in visited:
        visited.add(current)
        parents = [edge.text("event") for edge in nodes[current].records("follows") if edge.text("target") == target]
        if not parents:
            break
        current = parents[0]
    require(visited == nodes.keys(), f"history conflict: fork for {target}: disconnected chain")
    return key, nodes[key].child("base").value(target)


def validate_chains(events: Mapping[str, Record], closure: dict[str, set[str]]) -> None:
    targets = {target for event in events.values() for target in event.child("base").data}
    for target in sorted(targets):
        head(events, target)
        roots = [
            key
            for key, event in events.items()
            if target in event.child("base").data and not any(edge.text("target") == target for edge in event.records("follows"))
        ]
        root = roots[0]
        for key, event in events.items():
            if target in event.child("before").data and target not in event.child("base").data:
                require(root in closure[key], f"based target {target} is missing its base in {key}")
