"""Directed graph algorithms; callers own edge meaning and witness tie order."""

from __future__ import annotations

from collections import deque
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Iterator, Mapping
    from collections.abc import Set as AbstractSet

type Edges = Mapping[str, AbstractSet[str]]
type Order = Callable[[str], tuple[bool, str]]


def parents(
    roots: Iterable[str], edges: Edges, *, key: Order = lambda node: (False, node), excluded: AbstractSet[str] = frozenset()
) -> dict[str, str | None]:
    """Breadth-first discovery through real edges, with an explicit neighbor order."""
    result: dict[str, str | None] = {root: None for root in sorted(roots, key=key) if root not in excluded}
    pending = deque(result)
    while pending:
        current = pending.popleft()
        for target in sorted(edges.get(current, frozenset()), key=key):
            if target not in result and target not in excluded:
                result[target] = current
                pending.append(target)
    return result


def reachable(roots: Iterable[str], edges: Edges) -> set[str]:
    """Include roots and every node reachable from them, including target-only nodes."""
    return set(parents(roots, edges))


def path_witnesses(roots: Iterable[str], edges: Edges, *, key: Order = lambda node: (False, node)) -> dict[str, tuple[str, ...]]:
    """Return a shortest real-edge path per reached node, choosing ties by key."""
    pointers = parents(roots, edges, key=key)
    paths = {}
    for target in pointers:
        chain = [target]
        while (parent := pointers[chain[-1]]) is not None:
            chain.append(parent)
        paths[target] = tuple(reversed(chain))
    return paths


def reversed_edges(edges: Edges) -> dict[str, set[str]]:
    """Every vertex of `edges`, with the sources that point at it."""
    reverse: dict[str, set[str]] = {node: set() for node in edges}
    for source, targets in edges.items():
        for target in targets:
            reverse.setdefault(target, set()).add(source)
    return reverse


def strongly_connected_components(edges: Edges) -> set[frozenset[str]]:
    """Partition all vertices with two iterative passes, including isolated nodes."""
    reverse = reversed_edges(edges)
    seen: set[str] = set()
    finished = []
    for root in reverse:
        if root in seen:
            continue
        seen.add(root)
        stack: list[tuple[str, Iterator[str]]] = [(root, iter(edges.get(root, frozenset())))]
        while stack:
            node, children = stack[-1]
            target = next(children, None)
            if target is None:
                finished.append(node)
                stack.pop()
            elif target not in seen:
                seen.add(target)
                stack.append((target, iter(edges.get(target, frozenset()))))
    assigned: set[str] = set()
    groups: set[frozenset[str]] = set()
    for root in reversed(finished):
        if root not in assigned:
            group = frozenset(parents({root}, reverse, excluded=assigned))
            assigned.update(group)
            groups.add(group)
    return groups


def cyclic_components(edges: Edges) -> set[frozenset[str]]:
    """Return maximal cyclic components; singleton components require a self edge."""
    return {
        group
        for group in strongly_connected_components(edges)
        if len(group) > 1 or any(node in edges.get(node, frozenset()) for node in group)
    }


def derived_closure(roots: AbstractSet[str], requirements: Edges) -> set[str]:
    """Grow from supplied roots only when every input of a nonempty derivation exists.

    Requirements point from a derived node to its inputs. Empty requirements provide
    no grounding; a provider or writer must explicitly seed that node in roots.
    """
    supplied = set(roots)
    remaining = {node: len(inputs) for node, inputs in requirements.items() if inputs}
    consumers: dict[str, set[str]] = {}
    for node, inputs in requirements.items():
        for source in inputs:
            consumers.setdefault(source, set()).add(node)
    pending = deque(roots)
    while pending:
        source = pending.popleft()
        for node in consumers.get(source, ()):
            remaining[node] -= 1
            if remaining[node] == 0 and node not in supplied:
                supplied.add(node)
                pending.append(node)
    return supplied
