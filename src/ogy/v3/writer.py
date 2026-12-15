"""Publish a reader-checked candidate under one lock, restoring bytes and modes on failure."""

from __future__ import annotations

from dataclasses import replace
lazy from pathlib import Path

import any_yaml
from process_lock import LockHeldError

from ogy.v3.assignments import effective_answers, effective_snapshot, prescribed_options
from ogy.v3.candidates import option_snapshot, reviewed_history
from ogy.v3.checks import check
from ogy.v3.fingerprints import fingerprint
from ogy.v3.git_reader import repository_root
from ogy.v3.history import extend_history, require_import_mappings
from ogy.v3.history_events import references, require
from ogy.v3.history_write import resolve_history, retained_history
from ogy.v3.inspections import unpack_batch
from ogy.v3.links import Finding
from ogy.v3.model import Record, record_data, shape_error
from ogy.v3.mutations import lost_keys, operation_events
from ogy.v3.part_ids import identity_registry, normalize_allocations
from ogy.v3.protection import check_history
from ogy.v3.publication import documents, publish, reload_candidate, stage_candidate
from ogy.v3.records import thaw_value
from ogy.v3.reservations import removed_identities
from ogy.v3.rules import Rule
from ogy.v3.snapshot import Snapshot, entry_path, load_locked, require_contained
from ogy.v3.storage import StorageBaseline
from ogy.v3.storage_lock import acquire, working_root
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
        if working_root(root, source.repository) != baseline.root:
            return refused(source, "storage baseline belongs to another directory")
        root = baseline.root
        repository = repository_root(source.repository).resolve() if source.repository is not None else None
        require_contained(root, repository)
        lock = acquire(root, "ogy v3 put")
    except (LockHeldError, OSError, ValueError) as error:
        message = (
            f"base busy: another reader or writer holds {error.path}; retry after it finishes"
            if isinstance(error, LockHeldError)
            else str(error)
        )
        return refused(source, message)
    with lock:
        return save_locked(root, source, batch, events if events is not None else {}, content if content is not None else {})


def prepare_locked(
    current: Snapshot, source: Snapshot, batch: Value, events: dict[str, Value], content: dict[str, Value]
) -> tuple[Snapshot, BatchPreview]:
    """Reconstruct all writing evidence from the locked history and declared imports."""
    combined = extend_history(current.history, events, content)
    if protected := check_history(replace(source, answers=None), current):
        return current, BatchPreview(None, tuple(protected))
    authority = current
    if events or content:
        # Keep authored content intact until import validation; existing policy must not repair it first.
        literal = preview_batch(option_snapshot(current, Record({"sets": {}})), unpack_batch(batch)[0], preview_only=True)
        if literal.snapshot is None:
            return current, literal
        history = resolve_history(current, literal.snapshot, combined)
        authority = replace(
            current,
            history=history.reviewed(current.entries).reviewed(literal.snapshot.entries),
        )
        validate_import_application(current, literal.snapshot, authority, events)
        # Keep literal inspection baselines. Reserve policy losses when projected,
        # while all other imported retirements constrain this batch immediately.
        projected = effective_snapshot(authority)
        deferred = {key for address in authority.entries for key in lost_keys(authority, projected, address)}
        reserved, parts = removed_identities(history, literal.snapshot.entries)
        authority.reserved_ids |= reserved - {identity for scope, identity in deferred if scope == "entries"}
        authority.reserved_parts |= parts - deferred
    if source.answers is not None and sorted(source.answers, key=lambda answer: answer.id) != sorted(
        reviewed_history(authority), key=lambda answer: answer.id
    ):
        return current, refused(
            current,
            "durable history cannot rebuild reviewed prescriptions or complete reviewed answer history from explicit checking inputs",
        )
    result = prepare_save(authority, batch)
    if result.snapshot is not None and (protected := check_history(current, result.snapshot)):
        result = BatchPreview(None, tuple(protected))
    return authority, result


def validate_import_application(current: Snapshot, literal: Snapshot, authority: Snapshot, events: dict[str, Value]) -> None:
    """An imported prescription cannot discard actual content absent from its transition."""
    for answer, (_, option) in zip(effective_answers(authority), prescribed_options(authority), strict=True):
        if answer.id not in events:
            continue
        projected = option_snapshot(literal, option)
        effects = thaw_value(option.sets())
        for target in effects if isinstance(effects, dict) else ():
            if literal.entries.get(target) == projected.entries.get(target):
                continue
            live = current.entries.get(target)
            actual = fingerprint(record_data(live)) if live is not None else None
            before = references(authority.history.events[answer.id].value("before"))[target]
            require(before == actual, f"imported answer would replace live content outside its recorded transition: {target}")


def save_locked(root: Path, source: Snapshot, batch: Value, events: dict[str, Value], content: dict[str, Value]) -> BatchPreview:
    current = load_locked(root, repository=source.repository, bootstrap=True)
    current = replace(current, approval_claims=source.approval_claims)
    if current.errors:
        return prepare_save(current, batch)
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
        generated = operation_events(effective_snapshot(authority), candidate, result.members)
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
        changes = documents(root, candidate)
        repository = repository_root(source.repository).resolve() if source.repository is not None else None
        for path in changes:
            require_contained(path, repository)
        removed = {entry_path(root, address) for address in current.entries.keys() - candidate.entries.keys()}
        stage_candidate(root, changes, removed, candidate, findings)
        required = {entry_path(root, address) for address in current.entries} | set(current.observed_files)
        reloaded = publish(
            root,
            changes,
            removed,
            lambda: reload_candidate(root, candidate, findings, repository=source.repository),
            required=required,
        )
    except (ValueError, any_yaml.YAMLError) as error:
        return refused(current, str(error))
    return BatchPreview(reloaded, findings, preview_only=False)
