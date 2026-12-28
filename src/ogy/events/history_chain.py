from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple, cast

from ogy.events.history_events import require

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from typing import Protocol

    from ogy.entries.model import Record, Value
    from ogy.events.history_writes import Ledger

    class Based(Protocol):
        @property
        def base(self) -> Value: ...

    Join = Callable[[set[str]], Based | None]


def chain_parents(events: Mapping[str, Record], event: Record, target: str) -> list[str]:
    parents = []
    for edge in event.records("follows"):
        if edge.text("target") != target:
            continue
        key = edge.text("event")
        require(key in events, f"invalid follows reference {key} for {target}")
        if events[key].holds("base", target):
            parents.append(key)
    return parents


def observation(event: Record, target: str) -> bool:
    before, after = event.child("before").value(target), event.child("after").value(target)
    return isinstance(before, str) and before == after and event.text("operation") != "resolve"


class Shape(NamedTuple):
    nodes: dict[str, Record]
    roots: set[str]
    tips: set[str]
    competing: set[str]
    split: set[str]


def chain_shape(ledger: Ledger, target: str) -> Shape:
    found = ledger.memo.get(("shape", target))
    if found is None:
        found = ledger.memo["shape", target] = shaped(ledger.events, ledger.named(target), target)
    return cast("Shape", found)


def shaped(events: Mapping[str, Record], named: Mapping[str, Record], target: str) -> Shape:
    based = {key: event for key, event in named.items() if event.holds("base", target)}
    parents = {key: chain_parents(events, event, target) for key, event in based.items()}
    for key, edges in parents.items():
        require(
            len(edges) <= 1
            or based[key].text("operation") == "resolve"
            or not any(other in ancestry(parents, edge) for edge in edges for other in edges if other != edge),
            f"history conflict: fork for {target}: multiple predecessors in {key}",
        )
    followed = {parent for edges in parents.values() for parent in edges}
    hanging = {key for key, event in based.items() if parents[key] and key not in followed and observation(event, target)}
    nodes = {key: event for key, event in based.items() if key not in hanging}
    successors: dict[str, set[str]] = {}
    roots = set()
    for key in nodes:
        if not parents[key]:
            roots.add(key)
        for parent in parents[key]:
            require(parent in nodes and parent != key, f"invalid follows reference {parent} for {target}")
            successors.setdefault(parent, set()).add(key)
    covered = [ancestry(parents, key) for key, event in nodes.items() if event.text("operation") == "resolve"]
    competing = {
        key for children in successors.values() if len(children) > 1 and not any(children <= lines for lines in covered) for key in children
    }
    split = roots if len(roots) > 1 and not any(roots <= lines for lines in covered) else set()
    return Shape(nodes, roots, nodes.keys() - successors.keys(), competing, split)


def ancestry(parents: Mapping[str, list[str]], key: str) -> set[str]:
    found: set[str] = set()
    pending = [key]
    while pending:
        current = pending.pop()
        if current not in found:
            found.add(current)
            pending.extend(parents.get(current, ()))
    return found


def loose_observations(ledger: Ledger, target: str) -> frozenset[str]:
    found = ledger.memo.get(("loose", target))
    if found is None:
        found = ledger.memo["loose", target] = beside_chain(ledger, target)
    return cast("frozenset[str]", found)


def beside_chain(ledger: Ledger, target: str) -> frozenset[str]:
    nodes, roots, *_ = chain_shape(ledger, target)
    events = ledger.named(target)
    hanging = {key for key, event in events.items() if event.holds("base", target) and key not in nodes}
    started = {events[key].child("before").value(target) for key in roots}
    unbased = {
        key
        for key, event in events.items()
        if not event.holds("base", target)
        and (observation(event, target) or event.text("operation") == "resolve")
        and event.child("before").value(target) in started
    }
    return frozenset(hanging | unbased)


def head(ledger: Ledger, target: str, join: Join | None = None) -> tuple[tuple[str, ...], Value] | None:
    events = ledger.events
    nodes, _, tips, competing, split = chain_shape(ledger, target)
    if not nodes:
        return None
    if join is not None and (competing or split or len(tips) > 1) and (found := join(set(nodes))) is not None:
        return tuple(sorted(tips)), found.base
    require(not competing, f"history conflict: fork for {target}: multiple successors")
    require(len(tips) == 1 and not split, f"history conflict: fork for {target}: expected one chain head and root")
    key = next(iter(tips))
    parents = {name: chain_parents(events, event, target) for name, event in nodes.items()}
    require(ancestry(parents, key) == nodes.keys(), f"history conflict: fork for {target}: disconnected chain")
    return (key,), nodes[key].child("base").value(target)


def validate_chains(
    ledger: Ledger,
    closure: Mapping[str, set[str]],
    merged: Callable[[str], bool],
    *,
    forks: dict[str, tuple[str, ...]] | None = None,
) -> None:
    events = ledger.events
    targets = {target for event in events.values() for target in event.child("base").data}
    for target in sorted(targets):
        if not merged(target):
            if forks is None:
                head(ledger, target)
            else:
                _, _, tips, competing, split = chain_shape(ledger, target)
                competing = competing | split | (tips if len(tips) > 1 else set())
                if competing:
                    forks[target] = tuple(sorted({*forks.get(target, ()), *competing}))
        roots = [
            key
            for key, event in ledger.named(target).items()
            if event.holds("base", target)
            and not chain_parents(events, event, target)
            and not any(edge.text("target") == target for edge in event.records("follows"))
        ]
        loose = loose_observations(ledger, target)
        for key, event in ledger.named(target).items():
            if key not in loose and event.text("operation") != "move" and not event.holds("base", target):
                require(all(root in closure[key] for root in roots), f"based target {target} is missing its base in {key}")
