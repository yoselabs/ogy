"""Reader-issued baselines for inspected storage writes."""

from __future__ import annotations

from dataclasses import dataclass
lazy from pathlib import Path

from ogy.storage.part_ids import normalize_allocations
from ogy.storage.snapshot import Snapshot, load


@dataclass(frozen=True, init=False)
class StorageBaseline:
    """Only read_baseline issues this type; ordinary snapshots cannot stand in for it."""

    root: Path
    snapshot: Snapshot

    def __init__(self) -> None:
        message = "storage baselines are issued only by read_baseline"
        raise TypeError(message)


def read_baseline(root: Path, *, revision: str = ".", repository: Path | None = None, bootstrap: bool = False) -> StorageBaseline:
    baseline = object.__new__(StorageBaseline)
    snapshot = normalize_allocations(load(root, revision=revision, repository=repository, bootstrap=bootstrap))
    if snapshot.storage_root is None:
        message = "storage reader did not return its base identity"
        raise ValueError(message)
    object.__setattr__(baseline, "root", snapshot.storage_root)
    object.__setattr__(baseline, "snapshot", snapshot)
    return baseline
