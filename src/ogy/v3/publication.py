"""Serialize, check and publish candidates with exact rollback."""

from __future__ import annotations

import stat
import tempfile
from typing import TYPE_CHECKING
lazy from pathlib import Path

import any_yaml
from atomic_io import atomic_write_bytes

from ogy.v3.assignments import prescriptions
from ogy.v3.checks import check
from ogy.v3.history_write import history_documents
from ogy.v3.model import Value, literal_data, record_data, same_literal
from ogy.v3.part_ids import identity_registry, normalize_allocations
from ogy.v3.publication_recovery import (
    ImmutableFiles,
    ReloadRefusedError,
    TemporaryDirectories,
    before_image,
    forget_undo,
    inspect_path,
    journal_path,
    retain_undo,
    rollback,
)
from ogy.v3.snapshot import Snapshot, base_path, entry_path, load_locked, working_paths
from ogy.v3.storage_lock import lock_path
lazy from ogy.v3.links import Finding

if TYPE_CHECKING:
    from collections.abc import Callable


def documents(root: Path, candidate: Snapshot) -> dict[Path, Value]:
    result: dict[Path, Value] = {
        entry_path(root, address): literal_data(record_data(entry)) for address, entry in candidate.entries.items()
    }
    result[base_path(root)] = {"format": candidate.context.format, "constitution": candidate.context.constitution}
    result.update(history_documents(root, candidate.history))
    return result


def candidate_meaning(snapshot: Snapshot) -> Value:
    registry = identity_registry(snapshot)
    return {
        "format": snapshot.context.format,
        "constitution": snapshot.context.constitution,
        "history": snapshot.history.data(),
        "entries": {address: record_data(entry) for address, entry in snapshot.entries.items()},
        "prescriptions": [
            {"answer": item.answer, "decision": item.decision, "target": item.target, "path": list(item.path), "value": item.value}
            for item in sorted(prescriptions(snapshot), key=lambda item: (item.answer, item.decision, item.target, item.path))
        ],
        "identities": [list(key) for key in sorted(registry.known)],
    }


def finding_meanings(findings: tuple[Finding, ...]) -> list[tuple[object, ...]]:
    return [
        (f.identity, f.text, f.accepted_by, f.accepted_answers, f.field_path, f.obligation, f.result, f.obligation_subject)
        for f in findings
    ]


def reload_candidate(root: Path, candidate: Snapshot, findings: tuple[Finding, ...], *, repository: Path | None = None) -> Snapshot:
    reloaded = load_locked(root, repository=repository, recover=False)
    reloaded.approval_claims = candidate.approval_claims
    if reloaded.errors:
        message = "serialized candidate cannot reload: " + "; ".join(error.text for error in reloaded.errors)
        raise ReloadRefusedError(message)
    if not same_literal(candidate_meaning(candidate), candidate_meaning(reloaded)):
        message = "serialized candidate cannot rebuild entry meanings, reviewed prescriptions or allocated identities"
        raise ReloadRefusedError(message)
    if finding_meanings(tuple(check(reloaded))) != finding_meanings(findings):
        message = "serialized candidate changes structured findings on reload"
        raise ReloadRefusedError(message)
    return normalize_allocations(reloaded)


def stage_candidate(root: Path, changes: dict[Path, Value], removed: set[Path], candidate: Snapshot, findings: tuple[Finding, ...]) -> None:
    owner = base_path(root).parent
    parent = lock_path(root).parent
    if parent.is_relative_to(root):
        message = "candidate staging requires a directory outside the entry root"
        raise ReloadRefusedError(message)
    cleanup = TemporaryDirectories(label="candidate staging")
    temporary = tempfile.TemporaryDirectory(prefix=".ogy-v3-candidate-", dir=parent)
    cleanup.temporaries.append(temporary)
    try:
        staging = Path(temporary.name)
        staged_root = staging / root.relative_to(owner)
        staged_root.mkdir(parents=True, exist_ok=True)
        # Retain ledgers and other reader-visible files; copy no non-YAML project files.
        unchanged = working_paths(root, None, bootstrap=True) - changes.keys() - removed
        for path in unchanged:
            atomic_write_bytes(staging / path.relative_to(owner), path.read_bytes())
        for path, value in changes.items():
            any_yaml.replace(staging / path.relative_to(owner), value)
        reload_candidate(staged_root, candidate, findings)
        cleanup.cleanup()
    except BaseException as error:
        try:
            cleanup.cleanup(retry=True)
        except BaseException as failure:
            message = f"staging failed and temporary directory cleanup is incomplete: {temporary.name}"
            raise BaseExceptionGroup(message, [error, failure]) from error
        raise


def validate_destinations(paths: set[Path]) -> None:
    for path in sorted(paths):
        for parent in path.parents:
            inspected = inspect_path(parent)
            if inspected is not None and not stat.S_ISDIR(inspected.st_mode):
                message = f"destination ancestor is not a directory: {parent}"
                raise ReloadRefusedError(message)


def publish(
    root: Path, changes: dict[Path, Value], removed: set[Path], verify: Callable[[], Snapshot], *, required: set[Path] | None = None
) -> Snapshot:
    paths = set(changes) | removed
    immutable = {path for path in paths if path.is_relative_to(root / "history")}
    if immutable & removed or any(inspect_path(path) is not None for path in immutable):
        message = "history publication is create-only; an immutable destination already exists or was removed"
        raise ReloadRefusedError(message)
    validate_destinations(paths | {root / ".probe"})
    # Snapshot-observed documents require recovery even when serialized without a change.
    required = removed | (required or set())
    before = {path: before_image(path, required=path in required) for path in sorted(paths - immutable)}
    parents = {parent for path in paths for parent in path.parents} | {root, *root.parents}
    missing = {parent for parent in parents if inspect_path(parent) is None}
    journal = journal_path(root)
    created = ImmutableFiles(immutable)
    created.persist = lambda: retain_undo(journal, before, missing, created)
    try:
        created.prepare()
        created.persist()
        root.mkdir(parents=True, exist_ok=True)
        for path, value in changes.items():
            if path in immutable:
                created.create(path, value)
            else:
                any_yaml.replace(path, value)
        for path in sorted(removed):
            path.unlink()
        reloaded = verify()
        created.cleanup()
    except BaseException as error:
        rollback(before, missing, error, created)
        if inspect_path(journal) is not None:
            forget_undo(journal)
        raise
    forget_undo(journal)
    return reloaded
