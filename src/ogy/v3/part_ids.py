"""Qualified identity reservations carried by detached candidates, without durable history."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, cast

from ogy.v3.identities import collision_key
from ogy.v3.model import KINDS, Value, record_data, shape_error
from ogy.v3.schema import COMMON, SHAPES

if TYPE_CHECKING:
    from collections.abc import Iterator

    from ogy.v3.snapshot import Snapshot

type PartKey = tuple[str, str]


def collection_scope(owner: str, name: str) -> str:
    if not owner:
        return ""
    return f"{owner}{'/' if '#' in owner else '#'}{name}"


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


def removed_keys(snapshot: Snapshot) -> set[PartKey]:
    groups = {"step": "steps", "outcome": "outcomes", "option": "options", "entry": "entries", "fact": "facts", "state": "states"}
    result: set[PartKey] = set()
    for home, item in snapshot.reserved_parts:
        parts = item.id.removeprefix(home + "/").split("/")
        owner = "/".join(parts[:2])
        scope, identity, shape = "", "", ""
        for index in range(2, len(parts) - 1, 2):
            group = groups.get(parts[index])
            if group is None:
                break
            scope, identity, shape = collection_scope(owner, group), parts[index + 1], parts[index].capitalize()
            owner = f"{scope}/{identity}"
        if scope:
            result.add((scope, identity))
            result.update(part_keys(cast("dict[str, Value]", item.snapshot), shape, owner, effects=False))
    return result


@dataclass
class IdentityRegistry:
    known: set[PartKey]
    retired: frozenset[PartKey]
    baseline: frozenset[PartKey]
    live: frozenset[PartKey]
    seeds: dict[PartKey, str]
    declared: set[PartKey] = field(default_factory=set)

    def used(self, scope: str, *, seed: str = "", hypothetical: bool = False) -> set[str]:
        used = set()
        for key in self.baseline | self.declared:
            owner, identity = key
            if owner != scope:
                continue
            generated = key in self.seeds and key not in self.declared
            reference_only = key not in self.known
            same_live_seed = hypothetical and key in self.live and self.seeds.get(key) == seed
            if generated and (reference_only or same_live_seed):
                continue
            used.add(identity)
        return used

    def check_identity(self, scope: str, identity: str) -> None:
        if (scope, identity) in self.retired:
            shape_error(f"identity {scope}/{identity} is removed and cannot be reused", "id")


def identity_registry(snapshot: Snapshot) -> IdentityRegistry:
    live: set[PartKey] = set()
    references: set[PartKey] = set()
    for address, entry in snapshot.entries.items():
        live.add(("entries", collision_key(entry.text("id"))))
        live.update(part_keys(record_data(entry), entry.text("kind"), address, effects=False))
        references.update(part_keys(record_data(entry), entry.text("kind"), address))
    reserved = removed_keys(snapshot)
    reserved.update(("entries", collision_key(identity)) for identity in snapshot.reserved_ids)
    known = set(snapshot.allocated_ids) | live | reserved
    seeds = {(scope, identity): seed for scope, identity, seed in snapshot.allocated_seeds}
    return IdentityRegistry(known, frozenset((known - live) | reserved), frozenset(known | references), frozenset(live), seeds)
