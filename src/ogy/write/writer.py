"""Publish a reader-checked candidate under one lock, restoring bytes and modes on failure."""

from __future__ import annotations

from dataclasses import replace
lazy from pathlib import Path

import any_yaml

from ogy.check.checks import check, refuse_forks
from ogy.effective.candidates import reviewed_history
from ogy.effective.links import Finding
from ogy.entries.model import shape_error
from ogy.entries.rules import Rule
from ogy.events.history import extend_history, require_import_mappings
from ogy.events.returns import removed_identities
from ogy.review.transitions import transition_projection
from ogy.storage.history_write import resolve_history, retained_history
from ogy.storage.part_ids import identity_registry, normalize_allocations
from ogy.storage.snapshot import Snapshot, entry_path, load_locked, require_contained, working_copy_root, working_repository
from ogy.storage.storage import StorageBaseline
from ogy.storage.storage_lock import acquire
from ogy.write.mutations import operation_events
from ogy.write.publication import documents, publish, reload_candidate, stage_candidate
from ogy.write.transactions import BatchPreview, preview_batch
lazy from ogy.entries.model import Value
lazy from ogy.events.history import History


def refused(source: Snapshot, message: str) -> BatchPreview:
    return BatchPreview(None, (Finding(Rule.BATCH_SHAPE, "batch", message, occurrence=("writer",), snapshot=source.context),))


def prepare_save(
    source: Snapshot, batch: Value, *, replay_base: Snapshot | None = None, creation_history: History | None = None
) -> BatchPreview:
    result = preview_batch(source, batch, preview_only=False, replay_base=replay_base, creation_history=creation_history)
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


def save_batch(
    root: Path, baseline: StorageBaseline, batch: Value, *, events: dict[str, Value] | None = None, content: dict[str, Value] | None = None
) -> BatchPreview:
    """Publish candidates and declared history; imports verify neither displayed review nor authority."""
    if not isinstance(baseline, StorageBaseline) or baseline.snapshot.hypothetical:
        return refused(Snapshot(), "preview or hypothetical projections are not storage baselines (ogy-fmjr)")
    source = baseline.snapshot
    if source.errors:
        return prepare_save(replace(source, answers=None), batch)
    if source.context.requested_revision != "." or source.context.revision != ".":
        return refused(source, "only the working copy can be written")
    try:
        if working_copy_root(root, source.repository) != baseline.root:
            return refused(source, "storage baseline belongs to another directory")
        root = baseline.root
        repository = working_repository(root, source.repository)
        require_contained(root, repository)
        lock = acquire(root, "ogy v3 put")
    except (OSError, ValueError) as error:
        return refused(source, str(error))
    with lock:
        return save_locked(root, source, batch, events if events is not None else {}, content if content is not None else {})


def prepare_locked(
    current: Snapshot, source: Snapshot, batch: Value, events: dict[str, Value], content: dict[str, Value]
) -> tuple[Snapshot, BatchPreview]:
    """Reconstruct all writing evidence from the locked history and declared imports."""
    combined = extend_history(current.history, events, content)
    result = prepare_save(current, batch, replay_base=source, creation_history=combined if events or content else None)
    authority = replace(current, history=result.snapshot.history) if result.snapshot is not None else current
    if source.answers is not None and sorted(source.answers, key=lambda answer: answer.id) != sorted(
        reviewed_history(authority), key=lambda answer: answer.id
    ):
        return current, refused(
            current,
            "durable history cannot rebuild reviewed prescriptions or complete reviewed answer history from explicit checking inputs",
        )
    return authority, result


def save_locked(root: Path, source: Snapshot, batch: Value, events: dict[str, Value], content: dict[str, Value]) -> BatchPreview:
    current = load_locked(root, repository=source.repository, bootstrap=True, known=source)
    findings = refuse_forks(current)
    if findings or current.errors:
        return BatchPreview(None, findings) if findings else prepare_save(current, batch)
    current = replace(current, approval_claims=source.approval_claims)
    if not retained_history(source.history, current.history):
        return refused(current, "inspected immutable history changed or disappeared")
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
        require_import_mappings(events, content)
        authority, result = prepare_locked(current, source, batch, events, content)
        if not result.can_save or result.snapshot is None:
            return result
        candidate = result.snapshot
        generated = (
            {}
            if result.moved  # the move events are already in the candidate's history
            else operation_events(
                transition_projection(current, authority),
                candidate,
                result.members,
                imported=frozenset(events.keys() - current.history.events.keys()),
            )
        )
        if generated.keys() & events.keys():
            shape_error("generated event identity collides with import")
        # Only content present in the locked base is already immutable; imports remain provisional.
        combined = replace(extend_history(authority.history, generated, {}), baseline=authority.history.baseline)
        candidate.history = resolve_history(current, candidate, combined)
        candidate = replace(candidate, answers=None, hypothetical=False)
        findings = tuple(check(candidate, mode="storage"))
        if any(finding.check == "R1" for finding in findings):
            shape_error("history projection introduces an integrity finding: " + "; ".join(f.text for f in findings if f.check == "R1"))
        reserved, parts = removed_identities(candidate.history, candidate.entries)
        candidate.reserved_ids |= reserved
        candidate.reserved_parts |= parts
        normalize_allocations(candidate)
        changes = documents(root, candidate, current=current)
        repository = working_repository(root, source.repository)
        for path in changes:
            require_contained(path, repository)
        removed = {entry_path(root, address) for address in current.entries.keys() - candidate.entries.keys()}
        verified = stage_candidate(root, changes, removed, candidate, findings)
        required = {entry_path(root, address) for address in current.entries} | set(current.observed_files)
        reloaded = publish(
            root,
            changes,
            removed,
            lambda: reload_candidate(root, candidate, findings, repository=source.repository, verified=verified),
            required=required,
        )
    except (ValueError, any_yaml.YAMLError) as error:
        return refused(current, str(error))
    return BatchPreview(reloaded, findings, preview_only=False)
