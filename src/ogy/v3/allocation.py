"""Allocate candidate identities before the shared transaction validators run."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from ogy.v3.identities import collision_key
from ogy.v3.inspections import fingerprint
from ogy.v3.model import Record, ShapeError, Value, record_data, shape_error
from ogy.v3.part_ids import IdentityRegistry, PartKey, collection_items, identity_registry, owned_collections, part_keys
from ogy.v3.schema import SHAPES
from ogy.v3.values import typed_literal

if TYPE_CHECKING:
    from ogy.v3.snapshot import Snapshot


@dataclass(frozen=True)
class FieldFill:
    path: tuple[str | int, ...]
    shape: str
    field: str
    location: str


@dataclass(frozen=True)
class BatchMember:
    address: str
    operation: str
    patch: dict[str, Value]
    supplied: tuple[FieldFill, ...] = ()

    def data(self) -> Value:
        return {"address": self.address, self.operation: self.patch}


class MemberError(ShapeError):
    def __init__(self, error: ShapeError, member: BatchMember, index: int) -> None:
        super().__init__(str(error), error.field_path)
        self.address = member.address
        self.index = index


def identity_content(value: Value) -> Value:
    """Canonical multiset seed; authored collection order remains untouched."""
    if isinstance(value, float):
        return ["float", float.hex(value)]
    if isinstance(value, dict):
        return ["mapping", {key: identity_content(child) for key, child in value.items()}]
    if isinstance(value, list):
        return ["list", sorted((identity_content(item) for item in value), key=fingerprint)]
    return typed_literal(value)


def identity_seed(shape: str, data: Value) -> str:
    return f"{shape.lower()}-{fingerprint(identity_content(data))[:16]}"


def allocate_id(shape: str, data: Value, used: set[str], anonymous: set[str]) -> str:
    stem = identity_seed(shape, data)
    if stem in anonymous:
        shape_error("ambiguous anonymous records; supply explicit ids", "id")
    anonymous.add(stem)
    identity = stem
    suffix = 1
    while collision_key(identity) in used:
        identity = f"{stem}-{suffix}"
        suffix += 1
    return identity


def allocate_fields(data: dict[str, Value], shape: str, owner: str, registry: IdentityRegistry, *, hypothetical: bool = False) -> None:
    for form, scope, value, projected in owned_collections(data, shape, owner, hypothetical=hypothetical):
        if form == "target":
            continue
        nested = form.partition(":")[2]
        identified = form.startswith("map:") or "id" in SHAPES[nested]
        items = list(collection_items(value, form))
        explicit_ids = {identity for identity, _ in items if identity}
        anonymous: set[str] = set()
        for existing_identity, item in items:
            identity = existing_identity
            explicit = bool(identity)
            if identified and not identity and "id" not in item:
                seed = identity_seed(nested, item)
                used = registry.used(scope, seed=seed, hypothetical=projected) | explicit_ids
                identity = allocate_id(nested, item, used, anonymous)
                registry.seeds[scope, identity] = seed
                item["id"] = identity
            if identified and explicit:
                registry.check_identity(scope, identity)
            allocate_fields(item, nested, f"{scope}/{identity}" if identified else scope, registry, hypothetical=projected)


def allocate_batch(
    snapshot: Snapshot, members: list[BatchMember]
) -> tuple[list[BatchMember], frozenset[PartKey], frozenset[tuple[str, str, str]]]:
    """Kind-only creates request an id; explicit entry and local ids are always retained."""
    batch = deepcopy(members)
    registry = identity_registry(snapshot)
    remembered = set(registry.known)
    for member in batch:
        registry.declared.update(part_keys(member.patch, member.address.partition("/")[0], member.address if "/" in member.address else ""))
    used = registry.used("entries")
    used.update(collision_key(member.address.partition("/")[2]) for member in batch if "/" in member.address)
    anonymous: set[str] = set()
    member = BatchMember("batch", "patch", {})
    index = 0
    try:
        for index, original_member in enumerate(batch):
            member = original_member
            kind = member.address.partition("/")[0]
            explicit = "/" in member.address
            if not explicit:
                content = record_data(Record({"kind": kind}).patched(Record(member.patch)))
                member = replace(member, address=f"{kind}/{allocate_id(kind, content, used, anonymous)}")
                batch[index] = member
        for member in batch:
            registry.declared.update(part_keys(member.patch, member.address.partition("/")[0], member.address))
        for key in registry.declared:
            registry.seeds.pop(key, None)
        for current_index, member in enumerate(batch):
            index = current_index
            allocate_fields(member.patch, member.address.partition("/")[0], member.address, registry)
            remembered.add(("entries", collision_key(member.address.partition("/")[2])))
            remembered.update(part_keys(member.patch, member.address.partition("/")[0], member.address, effects=False))
        seeds = frozenset((scope, identity, seed) for (scope, identity), seed in registry.seeds.items())
        return batch, frozenset(remembered), seeds
    except ShapeError as error:
        raise MemberError(error, member, index) from error
