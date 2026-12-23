"""One identity registry combines live entries, event-derived reservations and candidate allocations."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from ogy.entries.identities import collision_key
from ogy.entries.model import record_data, shape_error
from ogy.entries.qualified_ids import PartKey, entry_keys, part_keys

if TYPE_CHECKING:
    from ogy.storage.snapshot import Snapshot


@dataclass
class IdentityRegistry:
    known: set[PartKey]
    retired: frozenset[PartKey]
    baseline: frozenset[PartKey]
    declared: set[PartKey] = field(default_factory=set)

    def used(self, scope: str) -> set[str]:
        return {identity for owner, identity in self.baseline | self.declared if owner == scope}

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
    reserved = set(snapshot.reserved_parts)
    reserved.update(("entries", collision_key(identity)) for identity in snapshot.reserved_ids)
    known = set(snapshot.allocated_ids) | live | reserved
    return IdentityRegistry(known, frozenset((known - live) | reserved), frozenset(known | references))


def normalize_allocations(snapshot: Snapshot) -> Snapshot:
    snapshot.allocated_ids = frozenset(identity_registry(snapshot).known)
    return snapshot


def reuses_retired(snapshot: Snapshot) -> bool:
    """A batch cannot conceal corrupt material presence by retiring the identity again."""
    retired = identity_registry(snapshot).retired
    return any(entry_keys(address, record_data(entry)) & retired for address, entry in snapshot.entries.items())
