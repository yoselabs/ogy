"""Reader-issued baselines for inspected storage writes."""

from __future__ import annotations

from dataclasses import dataclass
lazy from pathlib import Path

from ogy.v3.part_ids import identity_registry
from ogy.v3.snapshot import Snapshot, load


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
    snapshot = load(root, revision=revision, repository=repository, bootstrap=bootstrap)
    snapshot.allocated_ids = frozenset(identity_registry(snapshot).known)
    object.__setattr__(baseline, "root", ((repository / root) if repository is not None else root).resolve())
    object.__setattr__(baseline, "snapshot", snapshot)
    return baseline
