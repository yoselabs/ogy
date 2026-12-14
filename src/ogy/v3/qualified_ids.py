"""Schema-owned qualified identity traversal shared by allocation and durable history."""

from __future__ import annotations

lazy from collections.abc import Iterator

from ogy.v3.identities import collision_key
from ogy.v3.model import KINDS, Value
from ogy.v3.schema import COMMON, SHAPES

type PartKey = tuple[str, str]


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
    data: dict[str, Value], shape: str, owner: str, *, effects: bool = True, hypothetical: bool = False
) -> Iterator[tuple[str, str, Value, bool]]:
    fields = {**COMMON, **SHAPES.get(shape, {})} if shape in KINDS else SHAPES.get(shape, {})
    for name, value in data.items():
        form = fields.get(name, "")
        if form.startswith(("list:", "map:")):
            yield form, collection_scope(owner, name), value, hypothetical
        elif form in SHAPES and isinstance(value, dict):
            yield from owned_collections(value, form, collection_scope(owner, name), effects=effects, hypothetical=hypothetical)
        elif effects and form == "patches" and isinstance(value, dict):
            for target, patch in value.items():
                kind = target.partition("/")[0]
                if kind in KINDS:
                    yield "target", "entries", target.partition("/")[2], True
                    if isinstance(patch, dict):
                        yield from owned_collections(patch, kind, target, hypothetical=True)


def collection_items(value: Value, form: str) -> Iterator[tuple[str, dict[str, Value]]]:
    if form.startswith("list:") and isinstance(value, list):
        for item in value:
            if isinstance(item, dict):
                identity = item.get("id")
                yield identity if isinstance(identity, str) else "", item
    elif form.startswith("map:") and isinstance(value, dict):
        yield from ((name, item) for name, item in value.items() if isinstance(item, dict))


def part_keys(data: dict[str, Value], shape: str, owner: str, *, effects: bool = True) -> set[PartKey]:
    result: set[PartKey] = set()
    for form, scope, value, _ in owned_collections(data, shape, owner, effects=effects):
        if form == "target":
            if isinstance(value, str):
                result.add((scope, collision_key(value)))
            continue
        nested = form.partition(":")[2]
        identified = form.startswith("map:") or "id" in SHAPES[nested]
        for identity, item in collection_items(value, form):
            if identified and identity and scope:
                result.add((scope, identity))
            # Anonymous parents have no qualified child scope yet; sets still names its target.
            child_owner = f"{scope}/{identity}" if identified and identity and scope else "" if identified else scope
            result.update(part_keys(item, nested, child_owner, effects=effects))
    return result


def entry_keys(address: str, data: dict[str, Value] | None) -> set[PartKey]:
    """Material identities only; ancestry may guide matching without changing these durable keys."""
    if data is None:
        return set()
    kind, _, identity = address.partition("/")
    return {("entries", collision_key(identity)), *part_keys(data, kind, address, effects=False)}


def retired_keys(address: str, before: dict[str, Value] | None, after: dict[str, Value] | None) -> set[PartKey]:
    """One loss calculation includes descendants and excludes hypothetical option effects."""
    return entry_keys(address, before) - entry_keys(address, after)
