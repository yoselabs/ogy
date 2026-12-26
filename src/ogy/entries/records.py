"""Typed decision fields, separated from generic entry metadata."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from types import MappingProxyType
from typing import ClassVar, cast

from ogy.entries.check_scope import per_active_record
from ogy.entries.values import FillValue, Unresolved, Value, is_known, same_literal

type ReadOnlyValue = (
    str | int | float | bool | MappingProxyType[str, ReadOnlyValue] | tuple[ReadOnlyValue, ...] | Unresolved | FillValue | None
)


def copy_value[T](value: T) -> T:
    """A detached copy of stored content. `deepcopy` keeps a memo of every node, which plain trees never need."""
    if type(value) is str:
        return value
    if type(value) is dict:
        return cast("T", {key: item if type(item) is str else copy_value(item) for key, item in value.items()})
    if type(value) is list:
        return cast("T", [item if type(item) is str else copy_value(item) for item in value])
    return deepcopy(value)


def freeze_value(value: Value) -> ReadOnlyValue:
    if isinstance(value, dict):
        return MappingProxyType({key: freeze_value(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(freeze_value(item) for item in value)
    return value


def thaw_value(value: ReadOnlyValue) -> Value:
    if isinstance(value, MappingProxyType):
        return {key: thaw_value(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [thaw_value(item) for item in value]
    return value


@dataclass(frozen=True, eq=False, init=False)
class Record:
    __stored: dict[str, Value]
    __readonly: bool
    __hash__: ClassVar[None] = None

    def __init__(self, data: dict[str, Value], *, readonly: bool = False) -> None:
        object.__setattr__(self, "_Record__stored", copy_value(data) if readonly else data)
        object.__setattr__(self, "_Record__readonly", readonly)

    @classmethod
    def _shared(cls, data: dict[str, Value], *, readonly: bool) -> Record:
        """A sub-record of this record's own store: a read-only parent never changes and copies on every way out, so its children may
        share its parts instead of copying them again."""
        record = cls.__new__(cls)
        object.__setattr__(record, "_Record__stored", data)
        object.__setattr__(record, "_Record__readonly", readonly)
        return record

    def _part(self, key: str) -> Value:
        """One key as stored, uncopied: for building children of a record, never for callers."""
        found = self.__stored.get(key, Unresolved.MISSING) if key not in {"options", "sets"} else Unresolved.MISSING
        return found if self.__readonly else self.value(key)

    @property
    def frozen(self) -> bool:
        """A read-only record never changes, so holders may share it instead of copying it."""
        return self.__readonly

    @property
    def data(self) -> dict[str, Value]:
        """Generic metadata only; decision content has typed readers and an explicit codec."""
        data = {key: value for key, value in self.__stored.items() if key not in {"options", "sets"}}
        return copy_value(data) if self.__readonly else data

    def require_writable(self) -> None:
        if self.__readonly:
            message = "decision views are read-only; construct a new record"
            raise TypeError(message)

    def write(self, key: str, value: Value) -> None:
        self.require_writable()
        self.__stored[key] = value

    def drop(self, key: str) -> None:
        self.require_writable()
        self.__stored.pop(key, None)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Record) and same_literal(self.__stored, other.__stored)

    def value(self, key: str) -> Value:
        """One key of `data`, read without building the rest of it (every reader calls this; ogy-e9kc)."""
        if key in {"options", "sets"} or key not in self.__stored:
            return Unresolved.MISSING
        found = self.__stored[key]
        return copy_value(found) if self.__readonly and isinstance(found, (dict, list)) else found

    def has(self, key: str) -> bool:
        return key in self.__stored

    def holds(self, key: str, name: str) -> bool:
        """`child(key).has(name)` without building the child: history checks ask it of every event for every target."""
        found = self.__stored.get(key)
        return isinstance(found, dict) and key not in {"options", "sets"} and name in found

    def sets(self) -> ReadOnlyValue:
        """Read option effects without erasing an unresolved whole-map value."""
        return freeze_value(self.__stored.get("sets", {}))

    def options(self) -> tuple[Record, ...]:
        return per_active_record(self, ("options",), self.build_options)

    def build_options(self) -> tuple[Record, ...]:
        value = self.__stored.get("options", [])
        if not isinstance(value, list):
            return ()
        if self.__readonly:
            return tuple(Record._shared(item, readonly=True) for item in value if isinstance(item, dict))
        return tuple(Record(item, readonly=True) for item in value if isinstance(item, dict))

    def known(self) -> bool:
        return is_known(self.__stored)

    def text(self, key: str, default: str = "") -> str:
        value = self.value(key)
        return value if isinstance(value, str) else default

    def flag(self, key: str) -> bool:
        return self.value(key) is True

    def strings(self, key: str) -> list[str]:
        value = self.value(key)
        return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []

    def records(self, key: str) -> list[Record]:
        value = self._part(key)
        return [self.__child(item) for item in value if isinstance(item, dict)] if isinstance(value, list) else []

    def mapping(self, key: str) -> dict[str, Record]:
        value = self._part(key)
        return {name: self.__child(item) for name, item in value.items() if isinstance(item, dict)} if isinstance(value, dict) else {}

    def child(self, key: str) -> Record:
        value = self._part(key)
        return self.__child(value if isinstance(value, dict) else {})

    def __child(self, data: dict[str, Value]) -> Record:
        return Record._shared(data, readonly=True) if self.__readonly else Record(data)

    def selected(self, field: str = "proposal") -> list[Record]:
        chosen = self.child(field).value("chose")
        if not isinstance(chosen, str) or not chosen:
            return []
        options = [option for option in self.options() if same_literal(option.value("id"), chosen)]
        return options if len(options) == 1 else []

    def patched(self, patch: Record) -> Record:
        data = record_data(self)
        for key, value in record_data(patch).items():
            if value is None:
                data.pop(key, None)
            elif isinstance(value, dict):
                current = data.get(key, {})
                data[key] = record_data(Record(current if isinstance(current, dict) else {}).patched(Record(value)))
            else:
                data[key] = value
        return Record(data)

    @property
    def address(self) -> str:
        return f"{self.text('kind')}/{self.text('id')}"


def record_data(record: Record) -> dict[str, Value]:
    """Serialize complete stored content at validation, display and fingerprint boundaries."""
    return copy_value(record._Record__stored)
