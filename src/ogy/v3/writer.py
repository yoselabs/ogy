"""Publish a reader-checked candidate under one lock, restoring bytes and modes on failure."""

from __future__ import annotations

from dataclasses import replace
lazy from pathlib import Path

import any_yaml
from process_lock import LockHeldError

from ogy.v3.candidates import reviewed_history
from ogy.v3.git_reader import repository_root
from ogy.v3.links import Finding
from ogy.v3.part_ids import identity_registry
from ogy.v3.protection import check_history
from ogy.v3.publication import ReloadRefusedError, documents, publish, reload_candidate, stage_candidate
from ogy.v3.rules import Rule
from ogy.v3.snapshot import Snapshot, entry_path, load_locked, require_contained
from ogy.v3.storage import StorageBaseline
from ogy.v3.storage_lock import acquire
from ogy.v3.transactions import BatchPreview, preview_batch
lazy from ogy.v3.model import Value


def refused(source: Snapshot, message: str) -> BatchPreview:
    return BatchPreview(None, (Finding(Rule.BATCH_SHAPE, "batch", message, occurrence=("writer",), snapshot=source.context),))


def prepare_save(source: Snapshot, batch: Value) -> BatchPreview:
    result = preview_batch(source, batch, preview_only=False)
    if result.can_save and result.allocated:
        return BatchPreview(
            None,
            (
                Finding(
                    Rule.INSPECTED_TARGET,
                    "batch",
                    "save input must carry the concrete identities shown by preview",
                    occurrence=("writer", "explicit-identities"),
                    snapshot=source.context,
                ),
            ),
        )
    return result


def save_batch(root: Path, baseline: StorageBaseline, batch: Value) -> BatchPreview:
    """Save concrete preview members against inspected storage; reviewed_answers is internal projection state."""
    if not isinstance(baseline, StorageBaseline) or baseline.snapshot.reviewed_answers is not None:
        return refused(Snapshot(), "preview, reconstructed snapshots and internal reviewed_answers are not storage baselines (ogy-fmjr)")
    source = baseline.snapshot
    source = replace(source, reviewed_answers=reviewed_history(source))
    if source.context.requested_revision != "." or source.context.revision != ".":
        return refused(source, "only the working copy can be written")
    if source.repository is not None:
        root = source.repository / root
    if root.resolve() != baseline.root:
        return refused(source, "storage baseline belongs to another directory")
    root = baseline.root
    repository = repository_root(source.repository).resolve() if source.repository is not None else None
    require_contained(root, repository)
    expected = prepare_save(source, batch)
    if not expected.can_save or expected.snapshot is None:
        return expected
    try:
        lock = acquire(root, "ogy v3 put")
    except LockHeldError as error:
        return refused(source, f"base busy: another reader or writer holds {error.path}; retry after it finishes")
    with lock:
        return save_locked(root, source, batch)


def save_locked(root: Path, source: Snapshot, batch: Value) -> BatchPreview:
    current = load_locked(root, repository=source.repository, bootstrap=True)
    current = replace(current, answers=source.answers, approval_claims=source.approval_claims)
    stale = check_history(source, current)
    if stale:
        return BatchPreview(None, tuple(stale))
    current = replace(current, reviewed_answers=reviewed_history(source))
    result = prepare_save(current, batch)
    if not result.can_save or result.snapshot is None:
        return result
    candidate = result.snapshot
    if not identity_registry(source).retired <= identity_registry(current).retired:
        return BatchPreview(
            None,
            (
                Finding(
                    Rule.INSPECTED_TARGET,
                    "batch",
                    "inspected historical reservations disappeared; inspect the base again",
                    occurrence=("writer", "historical-reservations"),
                    snapshot=current.context,
                ),
            ),
        )
    try:
        changes = documents(root, candidate)
        repository = repository_root(source.repository).resolve() if source.repository is not None else None
        for path in changes:
            require_contained(path, repository)
        removed = {entry_path(root, address) for address in current.entries.keys() - candidate.entries.keys()}
        stage_candidate(root, changes, removed, candidate, result.findings)
        reloaded = publish(root, changes, removed, lambda: reload_candidate(root, candidate, result.findings, repository=source.repository))
    except (ReloadRefusedError, any_yaml.YAMLError) as error:
        return refused(current, str(error))
    return BatchPreview(reloaded, result.findings, preview_only=False)
