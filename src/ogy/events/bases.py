"""Store independent content at the locked event-writing boundary."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from ogy.entries.model import Value, record_data
from ogy.entries.values import Unresolved, is_missing, same_literal
from ogy.events.history_chain import head

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.entries.model import Record


class Events(Protocol):
    @property
    def events(self) -> Mapping[str, Record]: ...


class Snapshot(Protocol):
    """What the writer reads: the live entries and the retained events (no import of the snapshot module)."""

    @property
    def entries(self) -> Mapping[str, Record]: ...

    @property
    def history(self) -> Events: ...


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


def unbased_follows(snapshot: Snapshot, target: str) -> list[Value]:
    return [
        {"event": key, "target": target}
        for key, event in snapshot.history.events.items()
        if target in event.child("before").data and target not in event.child("base").data
    ]


def event_bases(snapshot: Snapshot, data: dict[str, Value], *, initializes: frozenset[str] = frozenset()) -> dict[str, Value]:
    """Answers restate bases; authored operation diffs alone update independent content."""
    before = data["before"]
    if not isinstance(before, dict):
        return data
    bases: dict[str, Value] = {}
    follows: list[Value] = []
    effective_answer = data.get("operation") == "answer" and data.get("condition") == "effective"
    for target in before:
        previous = head(snapshot.history.events, target)
        if previous is not None:
            key, base = previous
            bases[target] = base
            follows.append({"event": key, "target": target})
        elif target in initializes or (effective_answer and unbased_follows(snapshot, target)):
            # A no-effect answer after unbased history still orders after it; an edge needs a base to carry it.
            value = independent(snapshot, target)
            bases[target] = None if is_missing(value) else value
            follows.extend(unbased_follows(snapshot, target))
    return {**data, **({"base": bases} if bases else {}), **({"follows": follows} if follows else {})}


def operation_base(
    source: Snapshot, candidate: Snapshot, target: str, data: dict[str, Value], *, initializes: bool = False
) -> dict[str, Value]:
    data = event_bases(source, data)
    bases = data.get("base")
    if isinstance(bases, dict) and target in bases:
        base = Unresolved.MISSING if bases[target] is None else bases[target]
        value = carried(base, independent(source, target), independent(candidate, target))
        bases[target] = None if is_missing(value) else value
    elif initializes:
        value = independent(candidate, target)
        if not is_missing(value):
            data["base"] = {target: value}
            follows = unbased_follows(source, target)
            if follows:
                data["follows"] = follows
    return data
