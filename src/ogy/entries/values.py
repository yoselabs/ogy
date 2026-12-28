from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from math import isfinite


class Unresolved(Enum):
    MISSING = auto()
    UNKNOWN = auto()


@dataclass(frozen=True)
class FillValue:
    """An unbound named value at a schema-typed patch field."""

    name: str


type Value = str | int | float | bool | list[Value] | dict[str, Value] | Unresolved | FillValue | None


def is_missing(value: Value) -> bool:
    return value is Unresolved.MISSING


def at(value: Value, path: tuple[str, ...]) -> Value:
    for key in path:
        value = value.get(key, Unresolved.MISSING) if isinstance(value, dict) else Unresolved.MISSING
    return value


def typed_literal(value: Value) -> Value:
    if isinstance(value, Unresolved):
        return ["unresolved", value.name]
    if isinstance(value, FillValue):
        return ["fill", value.name]
    if isinstance(value, dict):
        return ["mapping", {key: typed_literal(item) for key, item in value.items()}]
    if isinstance(value, list):
        return ["list", [typed_literal(item) for item in value]]
    if isinstance(value, float) and not isfinite(value):
        return ["float", float.hex(value)]
    return [type(value).__name__, value]


def is_known(value: object) -> bool:
    if isinstance(value, (Unresolved, FillValue)):
        return False
    if isinstance(value, dict):
        return all(is_known(item) for item in value.values())
    if isinstance(value, list):
        return all(is_known(item) for item in value)
    return True


def fill_marker(value: object) -> FillValue | None:
    if isinstance(value, dict) and set(value) == {"fill"}:
        name = value["fill"]
        if isinstance(name, str) and name and all(char.isalnum() or char in "-_" for char in name):
            return FillValue(name)
    return None


def binding_marker(value: object) -> FillValue | None:
    return fill_marker({"fill": value.name} if isinstance(value, FillValue) else value)


def same_literal(left: Value, right: Value) -> bool:
    if type(left) is not type(right):
        return False
    if isinstance(left, float) and isinstance(right, float):
        return float.hex(left) == float.hex(right)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(map(same_literal, left, right, strict=True))
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(same_literal(value, right[key]) for key, value in left.items())
    return left == right
