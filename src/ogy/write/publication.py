"""Serialize, check and publish candidates with exact rollback."""

from __future__ import annotations

import tempfile
from typing import TYPE_CHECKING
lazy from pathlib import Path

from atomic_io import atomic_replace_bytes, atomic_write_bytes
from content_digest import digest_bytes

from ogy.check.checks import check
from ogy.check.src_inspection import work_tree
from ogy.effective.assignments import prescriptions
from ogy.entries.model import Value, literal_data, record_data, same_literal
from ogy.entries.rules import Rule
from ogy.events.history import validate_history
from ogy.storage.documents import document_bytes
from ogy.storage.history_write import history_documents
from ogy.storage.part_ids import identity_registry, normalize_allocations
from ogy.storage.path_inspection import refuse_legacy
from ogy.storage.publication_journal import UndoImage, UndoRecord
from ogy.storage.publication_recovery import (
    ImmutableFiles,
    ReloadRefusedError,
    TemporaryDirectories,
    before_image,
    forget_undo,
    inspect_path,
    journal_path,
    retain_undo,
    rollback,
    validate_destinations,
)
from ogy.storage.snapshot import Snapshot, base_path, entry_path, load_locked
from ogy.storage.sources import working_paths
from ogy.storage.storage_lock import lock_path, working_root
from ogy.write.staging import index_for, stage
lazy from ogy.effective.links import Finding

if TYPE_CHECKING:
    from collections.abc import Callable


def documents(root: Path, candidate: Snapshot, *, current: Snapshot | None = None) -> dict[Path, Value]:
    if (
        current is not None
        and candidate.history.events.keys() - current.history.events.keys()
        and candidate.entries == current.entries
        and (candidate.context.format, candidate.context.constitution) == (current.context.format, current.context.constitution)
    ):
        return history_documents(root, candidate.history)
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


def reload_candidate(
    root: Path, candidate: Snapshot, findings: tuple[Finding, ...], *, repository: Path | None = None, verified: Snapshot | None = None
) -> Snapshot:
    """Prove the files at `root` hold the candidate. Files that are byte for byte those of `verified`, a copy this has already
    proved, are not parsed and checked a second time; anything else is read in full."""
    reloaded = load_locked(root, repository=repository, recover=False, known=verified)
    reloaded.approval_claims = candidate.approval_claims
    reloaded.stray_files, reloaded.mcp_problem = (
        candidate.stray_files,
        candidate.mcp_problem,
    )  # what sits beside the staged copy is not its content
    if reloaded.repository is None:  # a staged copy sits outside the work tree; its source checks read the candidate's
        reloaded.repository = candidate.repository or work_tree(candidate.storage_root)
    if reloaded.errors:
        message = "serialized candidate cannot reload: " + "; ".join(error.text for error in reloaded.errors)
        raise ReloadRefusedError(message)
    if reloaded.forks:
        validate_history(reloaded.history, reloaded.entries)
    if not same_literal(candidate_meaning(candidate), candidate_meaning(reloaded)):
        message = "serialized candidate cannot rebuild entry meanings, reviewed prescriptions or allocated identities"
        raise ReloadRefusedError(message)
    checked = verified is not None and reloaded.parsed is not None and reloaded.parsed is verified.parsed
    if not checked and finding_meanings(tuple(check(reloaded))) != finding_meanings(findings):
        message = "serialized candidate changes structured findings on reload"
        raise ReloadRefusedError(message)
    return normalize_allocations(reloaded)


def stage_candidate(
    root: Path, changes: dict[Path, Value], removed: set[Path], candidate: Snapshot, findings: tuple[Finding, ...]
) -> Snapshot:
    return in_staging(root, changes, removed, lambda staged: reload_candidate(staged, candidate, findings))


def require_opens(root: Path, changes: dict[Path, Value], removed: set[Path], *, repository: Path | None) -> None:
    """Refuse a write whose result `ogy check` could not trust: it is staged, read and checked before anything is published."""

    def judge(staged: Path) -> Snapshot:
        loaded = load_locked(staged, recover=False)
        loaded.repository = loaded.repository or repository or work_tree(root)  # a staged copy sits outside the work tree
        broken = [f"{error.subject}: {error.text}" for error in loaded.errors]
        broken = broken or [f"{f.subject}: {f.text}" for f in check(loaded) if f.category == "integrity" and f.variant != Rule.HISTORY_FORK]
        if broken:
            message = f"the result would not open ({'; '.join(sorted(set(broken))[:3])}); nothing was changed"
            raise ReloadRefusedError(message)
        return loaded

    in_staging(root, changes, removed, judge)


def in_staging(root: Path, changes: dict[Path, Value], removed: set[Path], judge: Callable[[Path], Snapshot]) -> Snapshot:
    """Lay the write out beside the base, let `judge` read it, and clear it away."""
    owner = base_path(root).parent
    parent = lock_path(root).parent
    if parent.is_relative_to(root):
        message = "candidate staging requires a directory outside the entry root"
        raise ReloadRefusedError(message)
    cleanup = TemporaryDirectories(label="candidate staging")
    temporary = tempfile.TemporaryDirectory(prefix=".ogy-v3-candidate-", dir=parent, delete=False)
    cleanup.temporaries.append(temporary)
    try:
        staging = Path(temporary.name)
        staged_root = staging / "entries"
        staged_root.mkdir(parents=True, exist_ok=True)
        # Retain ledgers and other reader-visible files; copy no non-YAML project files.
        unchanged = working_paths(root, None, bootstrap=True) - changes.keys() - removed
        envelope = base_path(root)
        if inspect_path(envelope) is not None and envelope not in changes and envelope not in removed:
            unchanged.add(envelope)
        for path in unchanged:
            atomic_write_bytes(staging / path.relative_to(owner), path.read_bytes())
        for path, value in changes.items():
            atomic_replace_bytes(staging / path.relative_to(owner), document_bytes(path, value))
        verified = judge(staged_root)
        cleanup.cleanup()
    except BaseException as error:
        try:
            cleanup.cleanup(retry=True)
        except BaseException as failure:
            message = f"staging failed and temporary directory cleanup is incomplete: {temporary.name}"
            raise BaseExceptionGroup(message, [error, failure]) from error
        raise
    return verified


def publish(
    root: Path,
    changes: dict[Path, Value],
    removed: set[Path],
    verify: Callable[[], Snapshot],
    *,
    required: set[Path] | None = None,
    unmerged: frozenset[Path] = frozenset(),
) -> Snapshot:
    root = working_root(root)
    refuse_legacy(root, lambda path: inspect_path(path, follow_symlinks=False) is not None)
    paths = set(changes) | removed
    validate_destinations(root, paths | (required or set()) | {root / ".probe"})
    immutable = {path for path in paths if path.is_relative_to(root / "history")}
    if immutable & removed or any(inspect_path(path) is not None for path in immutable):
        message = "history publication is create-only; an immutable destination already exists or was removed"
        raise ReloadRefusedError(message)
    # Inspect observed documents before filtering; absence is never an unchanged file.
    required = removed | (required or set())
    before = {path: before_image(path, required=path in required) for path in sorted((paths | required) - immutable)}
    serialized = {path: document_bytes(path, value) for path, value in changes.items() if path not in immutable}
    serialized = {path: data for path, data in serialized.items() if (saved := before[path]) is None or saved[0] != data}
    mutable = {
        path: UndoImage(before[path], digest_bytes(serialized[path], length=64) if path in serialized else None)
        for path in sorted(serialized.keys() | removed)
    }
    parents = {parent for path in paths for parent in path.parents} | {root, *root.parents}
    missing = {parent for parent in parents if parent.is_relative_to(base_path(root).parent) and inspect_path(parent) is None}
    written = sorted(serialized.keys() | immutable | removed | (changes.keys() & unmerged))  # unchanged, and Git waits
    index = index_for(root, written) if written else None
    journal = journal_path(root)
    created = ImmutableFiles(immutable)
    created.persist = lambda: retain_undo(
        root, UndoRecord(mutable, missing, created.planned, created.witnesses, set(created.directories.values()))
    )
    try:
        created.prepare()
        created.persist()
        root.mkdir(parents=True, exist_ok=True)
        for path, value in changes.items():
            validate_destinations(root, {path})
            if path in immutable:
                created.create(path, value)
            elif path in serialized:
                atomic_replace_bytes(path, serialized[path])
        for path in sorted(removed):
            validate_destinations(root, {path})
            path.unlink()
        reloaded = verify()
        validate_destinations(root, {Path(temporary.name) for temporary in created.temporaries})
        created.cleanup()
        if index is not None:
            stage(index, written)  # last: nothing after it can fail, and a refusal here still takes every file back
    except BaseException as error:
        notices = rollback(root, mutable, missing, error, created)
        if notices:
            raise ReloadRefusedError(str(error) + "\n" + "\n".join(notices)) from error
        raise
    forget_undo(journal)
    return reloaded
