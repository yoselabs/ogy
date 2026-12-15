"""Schema-owned qualified identity traversal shared by allocation and durable history."""

from __future__ import annotations

from typing import Protocol
lazy from collections.abc import Iterator

from ogy.v3.check_scope import Scoped, per_record, per_snapshot
from ogy.v3.identities import collision_key
from ogy.v3.model import KINDS, Record, Value, record_data, shape_error
from ogy.v3.schema import COMMON, SHAPES

type PartKey = tuple[str, str]


class PartSnapshot(Scoped, Protocol):
    entries: dict[str, Record]
    reserved_parts: frozenset[PartKey]


def subject_items(address: str, entry: Record) -> list[tuple[str, Record]]:
    """The entry and its facts, states, steps and outcomes under their qualified subjects."""
    subjects = [(address, entry)]
    for group in ("facts", "states"):
        subjects.extend((f"{address}#{group}/{key}", part) for key, part in entry.mapping(group).items())
    for step in entry.records("steps"):
        identity = step.text("id")
        subjects.append((f"{address}#steps/{identity}", step))
        subjects.extend((f"{address}#outcomes/{identity}/{outcome.text('id')}", outcome) for outcome in step.records("outcomes"))
    return subjects


def reused_part_keys(snapshot: PartSnapshot) -> list[PartKey]:
    if not snapshot.reserved_parts:
        return []
    return per_snapshot(snapshot, ("reused-parts",), lambda: build_reused_part_keys(snapshot))


def build_reused_part_keys(snapshot: PartSnapshot) -> list[PartKey]:
    return [
        key
        for address, entry in snapshot.entries.items()
        for key in per_record(
            snapshot,
            entry,
            ("part-keys", address),
            lambda entry=entry, address=address: part_keys(record_data(entry), entry.text("kind"), address, effects=False),
        )
        & snapshot.reserved_parts
    ]


def collection_scope(owner: str, name: str) -> str:
    if not owner:
        return ""
    return f"{owner}{'/' if '#' in owner else '#'}{name}"


def part_address(scope: str, identity: str) -> str:
    owner, step, suffix = scope.partition("#steps/")
    if step and suffix.endswith("/outcomes"):
        return f"{owner}#outcomes/{suffix.removesuffix('/outcomes')}/{identity}"
    return f"{scope}/{identity}"


def owned_collections(
    data: dict[str, Value], shape: str, owner: str, *, effects: bool = True, hypothetical: bool = False, ancestry: bool = False
) -> Iterator[tuple[str, str, Value, bool]]:
    fields = {**COMMON, **SHAPES.get(shape, {})} if shape in KINDS else SHAPES.get(shape, {})
    for name, value in data.items():
        form = fields.get(name, "")
        if form.startswith(("list:", "map:")):
            yield form, collection_scope(owner, name), value, hypothetical
        elif form in SHAPES and isinstance(value, dict):
            if ancestry:
                yield f"record:{form}", collection_scope(owner, name), value, hypothetical
            else:
                yield from owned_collections(value, form, collection_scope(owner, name), effects=effects, hypothetical=hypothetical)
        elif effects and form == "patches" and isinstance(value, dict):
            for target, patch in value.items():
                kind = target.partition("/")[0]
                if kind in KINDS:
                    yield "target", "entries", target.partition("/")[2], True
                    if isinstance(patch, dict):
                        yield from owned_collections(patch, kind, target, hypothetical=True, ancestry=ancestry)


def collection_members(value: Value, form: str) -> Iterator[tuple[int, str, dict[str, Value]]]:
    if form.startswith("list:") and isinstance(value, list):
        for index, item in enumerate(value):
            if isinstance(item, dict):
                identity = item.get("id")
                yield index, identity if isinstance(identity, str) else "", item
    elif form.startswith("map:") and isinstance(value, dict):
        yield from ((index, name, item) for index, (name, item) in enumerate(value.items()) if isinstance(item, dict))
    elif form.startswith("record:") and isinstance(value, dict):
        identity = value.get("id")
        yield 0, identity if isinstance(identity, str) else "", value


def collection_items(value: Value, form: str) -> Iterator[tuple[str, dict[str, Value]]]:
    yield from ((identity, item) for _, identity, item in collection_members(value, form))


def part_values(
    data: dict[str, Value], shape: str, owner: str, *, effects: bool = True, ancestry: bool = False
) -> Iterator[tuple[PartKey, Value]]:
    """One traversal; optional matching ancestry never enters the durable key view."""
    for form, scope, value, _ in owned_collections(data, shape, owner, effects=effects, ancestry=ancestry):
        if form == "target":
            if isinstance(value, str):
                yield (scope, collision_key(value)), value
            continue
        nested = form.partition(":")[2]
        identified = form.startswith("map:") or "id" in SHAPES[nested]
        for index, identity, item in collection_members(value, form):
            if identified and identity and scope:
                yield (scope, identity), item
            # Anonymous parents have no qualified child scope yet; sets still names its target.
            child_owner = f"{scope}/{identity}" if identified and identity and scope else "" if identified else scope
            if ancestry and not identified and form.startswith("list:") and scope:
                child_owner = f"{scope}/[{index}]"
            yield from part_values(item, nested, child_owner, effects=effects, ancestry=ancestry)


def part_keys(data: dict[str, Value], shape: str, owner: str, *, effects: bool = True) -> set[PartKey]:
    return {key for key, _ in part_values(data, shape, owner, effects=effects)}


def inheritance_index(data: dict[str, Value], shape: str, owner: str) -> dict[PartKey, Value]:
    result: dict[PartKey, Value] = {}
    for key, value in part_values(data, shape, owner, effects=False, ancestry=True):
        if key in result:
            shape_error(f"duplicate qualified part {key[0]}/{key[1]}", "id")
        result[key] = value
    return result


def aligned_inheritance(data: dict[str, Value], prior: dict[str, Value], shape: str, owner: str) -> Value:
    """Match inherited fills with positional and embedded ancestry, separate from durable identities."""
    current: dict[int, PartKey] = {}
    for key, value in inheritance_index(data, shape, owner).items():
        if isinstance(value, dict):
            if id(value) in current:
                shape_error("duplicate part record in inheritance", "id")
            current[id(value)] = key
    return _aligned_value(data, prior, current, inheritance_index(prior, shape, owner))


def _aligned_value(value: Value, prior: Value, current: dict[int, PartKey], previous: dict[PartKey, Value]) -> Value:
    if isinstance(value, dict):
        if (key := current.get(id(value))) is not None:
            prior = previous.get(key)
        mapping = prior if isinstance(prior, dict) else {}
        return {name: _aligned_value(item, mapping.get(name), current, previous) for name, item in value.items()}
    if isinstance(value, list):
        items = prior if isinstance(prior, list) else []
        return [_aligned_value(item, items[index] if index < len(items) else None, current, previous) for index, item in enumerate(value)]
    return prior


def entry_keys(address: str, data: dict[str, Value] | None) -> set[PartKey]:
    """Material identities only; ancestry may guide matching without changing these durable keys."""
    if data is None:
        return set()
    kind, _, identity = address.partition("/")
    return {("entries", collision_key(identity)), *part_keys(data, kind, address, effects=False)}


def retired_keys(address: str, before: dict[str, Value] | None, after: dict[str, Value] | None) -> set[PartKey]:
    """One loss calculation includes descendants and excludes hypothetical option effects."""
    return entry_keys(address, before) - entry_keys(address, after)
