"""Raw v1 values that remember which leaves a mapper read, so a sweep can name every leaf nobody consumed.

A leaf path is the field path with `.` between keys and `[i]` for a list index. A mapper consumes a leaf by reading it through the
tracked mapping or list it was handed; reading a container's keys or length consumes nothing."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import SupportsIndex, cast, override
lazy from collections.abc import Iterator

lazy from ogy.v3.values import Value


@dataclass
class Census:
    """The leaf paths one raw value has had read, and the ones accounted for by a listed loss or a deferral."""

    read: set[str] = field(default_factory=set)
    waiting: set[str] = field(default_factory=set)


_last: list[object] = []  # [census, path, value] of the newest scalar read, for `decline`


def decline(raw: Value) -> None:
    """A coercion that turns a populated value of the wrong shape into nothing hands it back here: that read no longer counts."""
    if _last and _last[2] is raw:
        census, path = _last[0], _last[1]
        census.read.discard(path)  # type: ignore[attr-defined]


def mark(census: Census, where: str, found: Value) -> None:
    census.read.add(where)
    _last[:] = [census, where, found]


def container(found: object) -> bool:
    return not isinstance(found, str | int | float | bool | date | None)


def join(path: str, key: object) -> str:
    return f"{path}[{key}]" if isinstance(key, int) else (f"{path}.{key}" if path else str(key))


class TDict(dict[str, "Value"]):
    def __init__(self, raw: dict[str, Value], census: Census, path: str, names: dict[str, str] | None = None) -> None:
        super().__init__(raw)
        self.census, self.path, self.names = census, path, names or {}

    def child(self, key: str, found: Value) -> Value:
        where = join(self.path, self.names.get(key, key))
        if isinstance(found, dict) and found and not isinstance(found, TDict):
            wrapped = TDict(cast("dict[str, Value]", found), self.census, where)
            dict.__setitem__(self, key, wrapped)
            return wrapped
        if isinstance(found, list) and found and not isinstance(found, TList):
            wrapped_list = TList(cast("list[Value]", found), self.census, where)
            dict.__setitem__(self, key, wrapped_list)
            return wrapped_list
        if not container(found) or not found:
            mark(self.census, where, found)
        return found

    @override
    def __getitem__(self, key: str) -> Value:
        return self.child(key, dict.__getitem__(self, key))

    @override
    def get(self, key: str, default: Value = None) -> Value:  # type: ignore[override]
        return self.child(key, dict.__getitem__(self, key)) if key in self else default

    @override
    def items(self) -> list[tuple[str, Value]]:  # type: ignore[override]
        return [(key, self.child(key, dict.__getitem__(self, key))) for key in list(dict.keys(self))]

    @override
    def values(self) -> list[Value]:  # type: ignore[override]
        return [pair[1] for pair in self.items()]


class TList(list["Value"]):
    def __init__(self, raw: list[Value], census: Census, path: str) -> None:
        super().__init__(raw)
        self.census, self.path = census, path

    def child(self, index: int, found: Value) -> Value:
        where = join(self.path, index)
        if isinstance(found, dict) and found and not isinstance(found, TDict):
            wrapped = TDict(cast("dict[str, Value]", found), self.census, where)
            list.__setitem__(self, index, wrapped)
            return wrapped
        if isinstance(found, list) and found and not isinstance(found, TList):
            wrapped_list = TList(cast("list[Value]", found), self.census, where)
            list.__setitem__(self, index, wrapped_list)
            return wrapped_list
        if not container(found) or not found:
            mark(self.census, where, found)
        return found

    @override
    def __iter__(self) -> Iterator[Value]:
        return iter([self.child(i, list.__getitem__(self, i)) for i in range(len(self))])

    @override
    def __getitem__(self, index: SupportsIndex | slice) -> Value:  # type: ignore[override]
        if isinstance(index, slice):
            return [self.child(i, list.__getitem__(self, i)) for i in range(*index.indices(len(self)))]
        return self.child(int(index), list.__getitem__(self, index))


def tracked(raw: dict[str, Value], census: Census, path: str = "") -> TDict:
    return TDict(raw, census, path)


def raw_items(data: dict[str, Value]) -> list[tuple[str, Value]]:
    """The entries of a mapping without reading them."""
    return [(key, dict.__getitem__(data, key)) for key in dict.keys(data)]


def leaves(raw: Value, path: str = "") -> dict[str, Value]:
    """Every leaf of a raw value by path; an empty container is its own leaf, so an empty value is still accounted for."""
    if isinstance(raw, dict) and raw:
        found: dict[str, Value] = {}
        for key, item in raw_items(raw):
            found.update(leaves(item, join(path, key)))
        return found
    if isinstance(raw, list) and raw:
        found = {}
        for index in range(len(raw)):
            found.update(leaves(list.__getitem__(raw, index), join(path, index)))
        return found
    return {path: raw}


def covers(path: str, leaf: str) -> bool:
    """A loss or deferral recorded at `path` covers `leaf` when it is that leaf or lies under it."""
    return leaf == path or leaf.startswith((path + ".", path + "["))


def view(raw: Value, renames: dict[str, str]) -> TDict:
    """A tracked mapping over a tracked snapshot with some keys renamed; reads are recorded under the original names."""
    if not isinstance(raw, TDict):
        return TDict({renames.get(k, k): v for k, v in raw.items()} if isinstance(raw, dict) else {}, Census(), "")
    names = {renames.get(key, key): key for key, _ in raw_items(raw)}
    return TDict({renames.get(key, key): item for key, item in raw_items(raw)}, raw.census, raw.path, names)
