"""Bind typed field fills once for candidate batches and reviewed history."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import TYPE_CHECKING

from ogy.v3.model import KINDS, Record, literal_data, parse_fields, record_data, shape_error, validate, validate_field
from ogy.v3.schema import COMMON, SHAPES
from ogy.v3.values import Value, binding_marker

if TYPE_CHECKING:
    from collections.abc import Sequence


@dataclass(frozen=True)
class FieldFill:
    path: tuple[str | int, ...]
    shape: str
    field: str
    location: str


@dataclass(frozen=True)
class BoundFields:
    data: dict[str, Value]
    supplied: tuple[FieldFill, ...]


def bind_options(entry: Record, supplied: dict[str, Value]) -> tuple[Record, ...]:
    options = []
    for bound in bind_supplied([record_data(option) for option in entry.options()], "Option", supplied):
        parsed = parse_fields(bound.data, "Option")
        validate(parsed, "Option")
        options.append(Record(parsed, readonly=True))
    return tuple(options)


def bind_retained_option(option: Record, supplied: dict[str, Value]) -> Record:
    """Rebind one selected option; fills retained for other alternatives are irrelevant."""
    filled: list[FieldFill] = []
    data = bind_fills(record_data(option), "Option", supplied, set(), filled)
    validate_fills(data, filled)
    parsed = parse_fields(data, "Option")
    validate(parsed, "Option")
    return Record(parsed, readonly=True)


def bind_supplied(
    records: Sequence[dict[str, Value]], shape: str, supplied: dict[str, Value], *, defer_validation: bool = False
) -> tuple[BoundFields, ...]:
    """Bind once, refuse unused names across the group, and validate inherited field types.

    Candidate batches defer type validation until anonymous supplied records have identities.
    """
    used: set[str] = set()
    bound = []
    for data in records:
        filled: list[FieldFill] = []
        bound.append(BoundFields(bind_fills(data, shape, supplied, used, filled), tuple(filled)))
    if used != supplied.keys():
        shape_error("fills contain unused names", "fills")
    if not defer_validation:
        for item in bound:
            validate_fills(item.data, item.supplied)
    return tuple(bound)


def bind_fills(
    data: dict[str, Value],
    shape: str,
    supplied: dict[str, Value],
    used: set[str],
    filled: list[FieldFill],
    *,
    path: str = "entry",
    keys: tuple[str | int, ...] = (),
) -> dict[str, Value]:
    """Bind authored markers once; supplied replacements are complete field values, not new templates."""
    if shape not in SHAPES:
        shape_error(f"{path}: invalid patch target", path)
    fields = {**COMMON, **SHAPES[shape]} if shape in KINDS else SHAPES[shape]
    bound = deepcopy(data)
    for key, original in data.items():
        value = original
        if key not in fields:
            shape_error(f"{path}.{key}: unknown field", f"{path}.{key}")
        form = fields[key]
        location = f"{path}.{key}"
        marker = binding_marker(value)
        if key in {"id", "kind", "area"} and marker is not None:
            validate_field(value, form, location, identity=True)
        if marker is not None:
            bound[key] = literal_data(marker)
            if marker.name in supplied:
                used.add(marker.name)
                bound[key] = deepcopy(supplied[marker.name])
                filled.append(FieldFill((*keys, key), shape, key, location))
            continue
        if isinstance(value, dict) and form in SHAPES:
            bound[key] = bind_fills(value, form, supplied, used, filled, path=location, keys=(*keys, key))
        elif isinstance(value, list) and form.startswith("list:"):
            bound[key] = [
                bind_fills(item, form[5:], supplied, used, filled, path=f"{location}[{index}]", keys=(*keys, key, index))
                if isinstance(item, dict)
                else item
                for index, item in enumerate(value)
            ]
        elif isinstance(value, dict) and (form.startswith("map:") or form == "patches") and marker is None:
            bound[key] = {
                name: bind_fills(
                    item,
                    name.split("/")[0] if form == "patches" else form[4:],
                    supplied,
                    used,
                    filled,
                    path=f"{location}/{name}",
                    keys=(*keys, key, name),
                )
                if isinstance(item, dict)
                else item
                for name, item in value.items()
            }
    return bound


def validate_fills(data: dict[str, Value], filled: tuple[FieldFill, ...] | list[FieldFill]) -> None:
    """Validate supplied values at their inherited field types, including deletion null."""
    for fill in filled:
        value: Value = data
        for key in fill.path:
            match (value, key):
                case (dict() as mapping, str() as name):
                    value = mapping[name]
                case (list() as items, int() as index):
                    value = items[index]
                case _:
                    shape_error("invalid supplied field location", fill.location)
        fields = {**COMMON, **SHAPES[fill.shape]} if fill.shape in KINDS else SHAPES[fill.shape]
        parsed = parse_fields({fill.field: value}, fill.shape, patch=True)[fill.field]
        validate_field(parsed, fields[fill.field], fill.location)
