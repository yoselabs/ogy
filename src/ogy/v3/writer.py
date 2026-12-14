"""Publish an inspected candidate under one lock, restoring exact bytes on failure."""

from __future__ import annotations

from typing import cast
lazy from pathlib import Path

import any_yaml
from atomic_io import atomic_write_bytes
from process_lock import LockHeldError, ProcessLock

from ogy.v3.git_reader import repository_root
from ogy.v3.links import Finding
from ogy.v3.model import Value, literal_data, record_data, same_literal
from ogy.v3.rules import Rule
from ogy.v3.snapshot import Snapshot, load, require_contained
from ogy.v3.transactions import BatchPreview, preview_batch


def refused(source: Snapshot, message: str) -> BatchPreview:
    return BatchPreview(None, (Finding(Rule.BATCH_SHAPE, "batch", message, occurrence=("writer",), snapshot=source.context),))


def contains_next_line(value: Value) -> bool:
    if isinstance(value, str):
        return "\u0085" in value
    if isinstance(value, dict):
        return any(contains_next_line(key) or contains_next_line(child) for key, child in value.items())
    if isinstance(value, list):
        return any(contains_next_line(child) for child in value)
    return False


def documents(root: Path, candidate: Snapshot) -> dict[Path, Value]:
    base = root.parent / "base.yml" if root.name == "entries" else root / "base.yml"
    result: dict[Path, Value] = {root / f"{address}.yml": literal_data(record_data(entry)) for address, entry in candidate.entries.items()}
    result[base] = {"format": candidate.context.format, "constitution": candidate.context.constitution}
    for path, value in result.items():
        if contains_next_line(value):
            message = f"{path}: U+0085 cannot be saved without loss (shelf-akdx)"
            raise ValueError(message)
        # Compare literals, not a second schema or graph validation path.
        reloaded = cast("Value", any_yaml.load_plain(any_yaml.dump(value)))
        if not same_literal(value, reloaded):
            message = f"{path}: YAML serialization changes literal content"
            raise ValueError(message)
    return result


def publish(changes: dict[Path, Value], removed: set[Path]) -> None:
    paths = set(changes) | removed
    before = {path: path.read_bytes() if path.exists() else None for path in paths}
    missing = {parent for path in paths for parent in path.parents if not parent.exists()}
    try:
        for path, value in changes.items():
            any_yaml.replace(path, value)
        for path in sorted(removed):
            path.unlink()
    except BaseException:
        for path, content in before.items():
            if content is None:
                path.unlink(missing_ok=True)
            elif not path.exists() or path.read_bytes() != content:
                atomic_write_bytes(path, content)
        for directory in sorted(missing, key=lambda path: len(path.parts), reverse=True):
            if directory.is_dir():
                directory.rmdir()
        raise


def save_batch(root: Path, source: Snapshot, batch: Value) -> BatchPreview:
    """Re-read and validate an inspected batch under an exclusive lock; previews cannot be baselines.

    Publication exceptions, including interruptions, restore the original bytes before propagating.
    This does not claim recovery from an uncatchable process termination or machine failure.
    """
    if source.from_preview:
        return refused(source, "a snapshot built from a preview cannot be a write baseline (ogy-fmjr)")
    if source.context.requested_revision != "." or source.context.revision != ".":
        return refused(source, "only the working copy can be written")
    if source.repository is not None:
        root = source.repository / root
    root = root.absolute()
    repository = repository_root(source.repository).resolve() if source.repository is not None else None
    require_contained(root, repository)
    root = root.resolve()
    lock_path = root.parent / f".{root.name}.ogy.lock"
    require_contained(lock_path, repository)
    try:
        lock = ProcessLock.acquire_exclusive(lock_path, label="ogy v3 put")
    except LockHeldError as error:
        return refused(source, f"another writer holds {error.path}; retry after it finishes")
    with lock:
        current = load(root, repository=source.repository, bootstrap=True)
        result = preview_batch(current, batch, preview_only=False)
        if not result.can_save or result.snapshot is None:
            return result
        try:
            changes = documents(root, result.snapshot)
        except (ValueError, any_yaml.YAMLError) as error:
            return refused(current, str(error))
        for path in changes:
            require_contained(path, repository)
        removed = {root / f"{address}.yml" for address in current.entries.keys() - result.snapshot.entries.keys()}
        publish(changes, removed)
        return BatchPreview(load(root, repository=source.repository), result.findings, preview_only=False)
