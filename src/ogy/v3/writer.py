"""Publish a reader-checked candidate under one lock, restoring bytes and modes on failure."""

from __future__ import annotations

import stat
import tempfile
from dataclasses import replace
from typing import TYPE_CHECKING
lazy from pathlib import Path

import any_yaml
from atomic_io import atomic_write_bytes
from content_digest import digest
from process_lock import LockHeldError, ProcessLock

from ogy.v3.assignments import effective_answers, prescriptions
from ogy.v3.checks import check
from ogy.v3.git_reader import repository_root
from ogy.v3.links import Finding
from ogy.v3.model import Value, literal_data, record_data, same_literal
from ogy.v3.part_ids import identity_registry
from ogy.v3.rules import Rule
from ogy.v3.snapshot import Snapshot, base_path, load, require_contained, working_paths
from ogy.v3.storage import StorageBaseline
from ogy.v3.transactions import BatchPreview, preview_batch

if TYPE_CHECKING:
    from collections.abc import Callable


class ReloadRefusedError(ValueError):
    """The real reader could not reconstruct the candidate that was validated."""


def refused(source: Snapshot, message: str) -> BatchPreview:
    return BatchPreview(None, (Finding(Rule.BATCH_SHAPE, "batch", message, occurrence=("writer",), snapshot=source.context),))


def lock_path(root: Path) -> Path:
    """Stable per-base metadata in OS temporary storage, retained until OS cleanup.

    Never unlink a released lock file: another contender may already hold that inode.
    No lock metadata or parent directories are created in the base's directory tree.
    """
    return Path(tempfile.gettempdir()) / "ogy-v3-locks" / f"{digest(root.resolve().as_posix(), length=64)}.lock"


def contains_next_line(value: Value) -> bool:
    if isinstance(value, str):
        return "\u0085" in value
    if isinstance(value, dict):
        return any(contains_next_line(key) or contains_next_line(child) for key, child in value.items())
    if isinstance(value, list):
        return any(contains_next_line(child) for child in value)
    return False


def documents(root: Path, candidate: Snapshot) -> dict[Path, Value]:
    result: dict[Path, Value] = {root / f"{address}.yml": literal_data(record_data(entry)) for address, entry in candidate.entries.items()}
    result[base_path(root)] = {"format": candidate.context.format, "constitution": candidate.context.constitution}
    if any(contains_next_line(value) for value in result.values()):
        message = "U+0085 cannot be saved without loss (shelf-akdx)"
        raise ReloadRefusedError(message)
    return result


def candidate_meaning(snapshot: Snapshot) -> Value:
    registry = identity_registry(snapshot)
    return {
        "format": snapshot.context.format,
        "constitution": snapshot.context.constitution,
        "entries": {address: record_data(entry) for address, entry in snapshot.entries.items()},
        "prescriptions": [
            {"answer": item.answer, "decision": item.decision, "target": item.target, "path": list(item.path), "value": item.value}
            for item in sorted(prescriptions(snapshot), key=lambda item: (item.answer, item.decision, item.target, item.path))
        ],
        "identities": [list(key) for key in sorted(registry.known)],
    }


def finding_meanings(findings: tuple[Finding, ...]) -> list[tuple[object, ...]]:
    return [(f.identity, f.text, f.accepted_by, f.field_path, f.obligation, f.result, f.obligation_subject) for f in findings]


def reload_candidate(root: Path, candidate: Snapshot, findings: tuple[Finding, ...], *, repository: Path | None = None) -> Snapshot:
    reloaded = load(root, repository=repository)
    reloaded.approval_claims = candidate.approval_claims
    if reloaded.errors:
        message = "serialized candidate cannot reload: " + "; ".join(error.text for error in reloaded.errors)
        raise ReloadRefusedError(message)
    if not same_literal(candidate_meaning(candidate), candidate_meaning(reloaded)):
        message = "serialized candidate cannot rebuild entry meanings, reviewed prescriptions or allocated identities"
        raise ReloadRefusedError(message)
    if candidate.answers is not None and sorted(candidate.answers, key=lambda answer: answer.id) != sorted(
        effective_answers(reloaded), key=lambda answer: answer.id
    ):
        message = "serialized candidate cannot rebuild reviewed answer history"
        raise ReloadRefusedError(message)
    if finding_meanings(tuple(check(reloaded))) != finding_meanings(findings):
        message = "serialized candidate changes structured findings on reload"
        raise ReloadRefusedError(message)
    reloaded.answers = candidate.answers
    reloaded.allocated_ids = frozenset(identity_registry(reloaded).known)
    return reloaded


def stage_candidate(root: Path, changes: dict[Path, Value], removed: set[Path], candidate: Snapshot, findings: tuple[Finding, ...]) -> None:
    owner = base_path(root).parent
    with tempfile.TemporaryDirectory(prefix="ogy-v3-candidate-") as temporary:
        staging = Path(temporary)
        staged_root = staging / root.relative_to(owner)
        staged_root.mkdir(parents=True, exist_ok=True)
        # Retain ledgers and other reader-visible files; copy no non-YAML project files.
        unchanged = working_paths(root, None) - changes.keys() - removed if root.is_dir() else set()
        for path in unchanged:
            atomic_write_bytes(staging / path.relative_to(owner), path.read_bytes())
        for path, value in changes.items():
            any_yaml.replace(staging / path.relative_to(owner), value)
        reload_candidate(staged_root, candidate, findings)


def publish(root: Path, changes: dict[Path, Value], removed: set[Path], verify: Callable[[], Snapshot]) -> Snapshot:
    paths = set(changes) | removed
    before = {path: (path.read_bytes(), stat.S_IMODE(path.stat().st_mode)) if path.exists() else None for path in paths}
    missing = {parent for path in paths for parent in path.parents if not parent.exists()}
    missing.update(parent for parent in (root, *root.parents) if not parent.exists())
    try:
        root.mkdir(parents=True, exist_ok=True)
        for path, value in changes.items():
            any_yaml.replace(path, value)
        for path in sorted(removed):
            path.unlink()
        return verify()
    except BaseException:
        for path, saved in before.items():
            if saved is None:
                path.unlink(missing_ok=True)
            else:
                content, mode = saved
                if not path.exists() or path.read_bytes() != content:
                    atomic_write_bytes(path, content)
                path.chmod(mode)
        for directory in sorted(missing, key=lambda path: len(path.parts), reverse=True):
            if directory.is_dir():
                directory.rmdir()
        raise


def allocation_changes(source: Snapshot, expected: Snapshot, current: Snapshot, candidate: Snapshot) -> bool:
    return expected.allocated_ids - identity_registry(source).known != candidate.allocated_ids - identity_registry(current).known


def save_batch(root: Path, baseline: StorageBaseline, batch: Value) -> BatchPreview:
    """Validate against an inspected storage baseline and reloaded bytes; roll back publication failures."""
    if not isinstance(baseline, StorageBaseline):
        return refused(Snapshot(), "preview or reconstructed snapshots are not reader-issued storage baselines (ogy-fmjr)")
    source = baseline.snapshot
    if source.context.requested_revision != "." or source.context.revision != ".":
        return refused(source, "only the working copy can be written")
    if source.repository is not None:
        root = source.repository / root
    if root.resolve() != baseline.root:
        return refused(source, "storage baseline belongs to another directory")
    root = baseline.root
    repository = repository_root(source.repository).resolve() if source.repository is not None else None
    require_contained(root, repository)
    expected = preview_batch(source, batch, preview_only=False)
    if not expected.can_save or expected.snapshot is None:
        return expected
    try:
        lock = ProcessLock.acquire_exclusive(lock_path(root), label="ogy v3 put")
    except LockHeldError as error:
        return refused(source, f"another writer holds {error.path}; retry after it finishes")
    with lock:
        return save_locked(root, source, expected.snapshot, batch)


def save_locked(root: Path, source: Snapshot, expected: Snapshot, batch: Value) -> BatchPreview:
    current = load(root, repository=source.repository, bootstrap=True)
    current = replace(current, answers=source.answers, approval_claims=source.approval_claims)
    result = preview_batch(current, batch, preview_only=False)
    if not result.can_save or result.snapshot is None:
        return result
    candidate = result.snapshot
    if allocation_changes(source, expected, current, candidate):
        return BatchPreview(
            None,
            (
                Finding(
                    Rule.INSPECTED_TARGET,
                    "batch",
                    "inspected allocation changed; preview the batch again",
                    occurrence=("writer", "allocation"),
                    snapshot=current.context,
                ),
            ),
        )
    try:
        changes = documents(root, candidate)
        repository = repository_root(source.repository).resolve() if source.repository is not None else None
        for path in changes:
            require_contained(path, repository)
        removed = {root / f"{address}.yml" for address in current.entries.keys() - candidate.entries.keys()}
        stage_candidate(root, changes, removed, candidate, result.findings)
        reloaded = publish(root, changes, removed, lambda: reload_candidate(root, candidate, result.findings, repository=source.repository))
    except (ReloadRefusedError, any_yaml.YAMLError) as error:
        return refused(current, str(error))
    return BatchPreview(reloaded, result.findings, preview_only=False)
