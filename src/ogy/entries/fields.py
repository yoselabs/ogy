from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.entries.values import Unresolved, Value, is_missing, same_literal

if TYPE_CHECKING:
    from collections.abc import Iterator

Path = tuple[str, ...]


def prescribed_fields(value: Value, path: Path = ()) -> Iterator[tuple[Path, Value]]:
    if isinstance(value, dict):
        yield path, {}
        for key, child in value.items():
            yield from prescribed_fields(child, (*path, key))
    else:
        yield path, value


def leaf_fields(patch: Value) -> dict[Path, Value]:
    return {path: value for path, value in prescribed_fields(patch) if not isinstance(value, dict)}


def changed_values(before: Value, after: Value) -> dict[Path, Value]:
    old, new = dict(prescribed_fields(before)), dict(prescribed_fields(after))
    return {
        path: new.get(path, Unresolved.MISSING)
        for path in old.keys() | new.keys()
        if (path in old) != (path in new) or not same_literal(old.get(path), new.get(path))
    }


def same_field_changed(left: dict[Path, Value], right: dict[Path, Value]) -> bool:
    for path, value in left.items():
        for other, new in right.items():
            shorter, parent = (path, value) if len(path) <= len(other) else (other, new)
            longer = other if shorter == path else path
            if longer[: len(shorter)] == shorter and not (isinstance(parent, dict) and (path != other or value == new == {})):
                return True
    return False


def carried(base: Value, old: Value, new: Value) -> Value:
    if same_literal(old, new):
        return base
    if not isinstance(new, dict):
        return new
    result = dict(base) if isinstance(base, dict) else {}
    previous = old if isinstance(old, dict) else {}
    for key in dict.fromkeys([*previous, *new]):
        child = carried(result.get(key, Unresolved.MISSING), previous.get(key, Unresolved.MISSING), new.get(key, Unresolved.MISSING))
        if is_missing(child):
            result.pop(key, None)
        else:
            result[key] = child
    return result
