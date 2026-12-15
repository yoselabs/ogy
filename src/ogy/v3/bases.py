"""Store independent content at the locked event-writing boundary."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.history_chain import head
from ogy.v3.model import Value, record_data
from ogy.v3.values import Unresolved, is_missing, same_literal

if TYPE_CHECKING:
    from ogy.v3.snapshot import Snapshot


def carried(base: Value, old: Value, new: Value) -> Value:
    """Carry the change from `old` to `new` onto `base`; absent, an empty mapping and a value are distinct states."""
    if same_literal(old, new):
        return base
    if not isinstance(new, dict):
        return new
    result = dict(base) if isinstance(base, dict) else {}
    previous = old if isinstance(old, dict) else {}
    for key in previous.keys() | new.keys():
        child = carried(result.get(key, Unresolved.MISSING), previous.get(key, Unresolved.MISSING), new.get(key, Unresolved.MISSING))
        if is_missing(child):
            result.pop(key, None)
        else:
            result[key] = child
    return result


def independent(snapshot: Snapshot, target: str) -> Value:
    entry = snapshot.entries.get(target)
    return record_data(entry) if entry is not None else Unresolved.MISSING


def event_bases(snapshot: Snapshot, data: dict[str, Value], *, initializes: frozenset[str] = frozenset()) -> dict[str, Value]:
    """Answers restate bases; authored operation diffs alone update independent content."""
    before = data["before"]
    if not isinstance(before, dict):
        return data
    bases: dict[str, Value] = {}
    follows: list[Value] = []
    for target in before:
        previous = head(snapshot.history.events, target)
        if previous is not None:
            key, base = previous
            bases[target] = base
            follows.append({"event": key, "target": target})
        elif target in initializes:
            value = independent(snapshot, target)
            bases[target] = None if is_missing(value) else value
    return {**data, **({"base": bases} if bases else {}), **({"follows": follows} if follows else {})}


def operation_base(source: Snapshot, candidate: Snapshot, target: str, data: dict[str, Value]) -> dict[str, Value]:
    data = event_bases(source, data)
    bases = data.get("base")
    if isinstance(bases, dict) and target in bases:
        base = Unresolved.MISSING if bases[target] is None else bases[target]
        value = carried(base, independent(source, target), independent(candidate, target))
        bases[target] = None if is_missing(value) else value
    return data
