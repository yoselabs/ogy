"""Serialize, check and publish candidates with exact rollback."""

from __future__ import annotations

import stat
import tempfile
from dataclasses import dataclass, field
from typing import TYPE_CHECKING
lazy from os import stat_result
lazy from pathlib import Path

import any_yaml
from atomic_io import atomic_write_bytes, fsync_directory, write_new_bytes

from ogy.v3.assignments import prescriptions
from ogy.v3.candidates import reviewed_history
from ogy.v3.checks import check
from ogy.v3.history_write import history_documents
from ogy.v3.model import Value, literal_data, record_data, same_literal
from ogy.v3.part_ids import identity_registry, normalize_allocations
from ogy.v3.path_inspection import inspect_path as inspect_storage_path
from ogy.v3.snapshot import Snapshot, base_path, entry_path, load_locked, working_paths
from ogy.v3.storage_lock import lock_path
lazy from ogy.v3.links import Finding

if TYPE_CHECKING:
    from collections.abc import Callable


class ReloadRefusedError(ValueError):
    """The real reader could not reconstruct the candidate that was validated."""


@dataclass(kw_only=True)
class TemporaryDirectories:
    """One bounded cleanup budget for private staging and immutable-file witnesses."""

    label: str = "private witness"
    temporaries: list[tempfile.TemporaryDirectory[str]] = field(default_factory=list)
    cleanup_attempts: dict[str, tuple[int, BaseException | None]] = field(default_factory=dict)

    def cleanup_directory(self, temporary: tempfile.TemporaryDirectory[str], limit: int) -> BaseException | None:
        count, failure = self.cleanup_attempts.get(temporary.name, (0, None))
        while True:
            try:
                if inspect_storage_path(Path(temporary.name), follow_symlinks=False) is None:
                    self.temporaries.remove(temporary)
                    failure = None
                    break
            except BaseException as error:
                failure = error
                count += 1
                if count >= limit:
                    break
                continue
            if count >= limit:
                break
            count += 1
            try:
                temporary.cleanup()
            except BaseException as error:
                failure = error
                if count >= limit:
                    break
            else:
                self.temporaries.remove(temporary)
                failure = None
                break
        if failure is not None:
            failure.add_note(f"{self.label} cleanup failed: {temporary.name}")
            self.cleanup_attempts[temporary.name] = (count, failure)
        else:
            self.cleanup_attempts.pop(temporary.name, None)
        return failure

    def cleanup(self, *, retry: bool = False) -> None:
        """Allow at most two attempts per owned directory, including a first attempt in rollback."""
        errors = []
        limit = 2 if retry else 1
        for temporary in tuple(self.temporaries):
            failure = self.cleanup_directory(temporary, limit)
            if failure is not None:
                errors.append(failure)
        if len(errors) == 1:
            raise errors[0]
        if errors:
            message = f"could not remove {self.label} directories"
            raise BaseExceptionGroup(message, errors)


@dataclass
class ImmutableFiles(TemporaryDirectories):
    """Keep a private hard link so rollback can prove ownership even after an interrupted create."""

    planned: set[Path]
    witnesses: dict[Path, tuple[int, int]] = field(default_factory=dict)
    directories: dict[Path, Path] = field(default_factory=dict)

    def create(self, path: Path, value: Value) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.parent not in self.directories:
            temporary = tempfile.TemporaryDirectory(prefix=".ogy-v3-owned-", dir=path.parent)
            self.temporaries.append(temporary)
            self.directories[path.parent] = Path(temporary.name)
        witness = self.directories[path.parent] / f"{len(self.witnesses)}.tmp"
        write_new_bytes(witness, any_yaml.dump(value).encode("utf-8"))
        prepared = inspect_path(witness)
        if prepared is None:
            message = f"private witness disappeared before publication: {witness}"
            raise ReloadRefusedError(message)
        self.witnesses[path] = (prepared.st_dev, prepared.st_ino)
        path.hardlink_to(witness)
        fsync_directory(path.parent)

    def remove_owned(self, path: Path, expected: tuple[int, int]) -> None:
        actual = inspect_storage_path(path, follow_symlinks=False)
        if actual is None:
            return
        if (actual.st_dev, actual.st_ino) == expected:
            path.unlink()

    def preserves(self, directory: Path) -> bool:
        return any(
            path.is_relative_to(directory) and inspect_storage_path(path, follow_symlinks=False) is not None for path in self.planned
        )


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
    reloaded = load_locked(root, repository=repository)
    reloaded.approval_claims = candidate.approval_claims
    if reloaded.errors:
        message = "serialized candidate cannot reload: " + "; ".join(error.text for error in reloaded.errors)
        raise ReloadRefusedError(message)
    if not same_literal(candidate_meaning(candidate), candidate_meaning(reloaded)):
        message = "serialized candidate cannot rebuild entry meanings, reviewed prescriptions or allocated identities"
        raise ReloadRefusedError(message)
    if candidate.answers is not None and sorted(candidate.answers, key=lambda answer: answer.id) != sorted(
        reviewed_history(reloaded), key=lambda answer: answer.id
    ):
        message = "serialized candidate cannot rebuild reviewed answer history"
        raise ReloadRefusedError(message)
    if finding_meanings(tuple(check(reloaded))) != finding_meanings(findings):
        message = "serialized candidate changes structured findings on reload"
        raise ReloadRefusedError(message)
    reloaded.answers = candidate.answers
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


def inspect_path(path: Path) -> stat_result | None:
    """Only genuine absence can discard a before-image or mark a directory as new."""
    try:
        return inspect_storage_path(path)
    except ValueError as error:
        message = f"publication inspection failed for {path}: {error}"
        raise ReloadRefusedError(message) from error


def before_image(path: Path, *, required: bool = False) -> tuple[bytes, int] | None:
    inspected = inspect_path(path)
    if inspected is None:
        if required:
            message = f"known publication target has no inspectable before-image: {path}"
            raise ReloadRefusedError(message)
        return None
    try:
        return path.read_bytes(), stat.S_IMODE(inspected.st_mode)
    except OSError as error:
        message = f"publication before-image unavailable for {path}: {error}"
        raise ReloadRefusedError(message) from error


def restore_path(path: Path, saved: tuple[bytes, int] | None) -> None:
    if saved is None:
        if inspect_path(path) is not None:
            path.unlink()
    else:
        content, mode = saved
        try:
            unchanged = path.read_bytes() == content
        except OSError:
            # A failed comparison cannot invalidate the recoverable before-image.
            unchanged = False
        if not unchanged:
            atomic_write_bytes(path, content)
        path.chmod(mode)


def rollback(
    before: dict[Path, tuple[bytes, int] | None], missing: set[Path], error: BaseException, immutable: ImmutableFiles | None = None
) -> None:
    errors = []
    if immutable is not None:
        for path, witness in immutable.witnesses.items():
            try:
                immutable.remove_owned(path, witness)
            except BaseException as failure:
                errors.append(failure)
        try:
            immutable.cleanup(retry=True)
        except BaseException as failure:
            errors.append(failure)
    for path, saved in before.items():
        try:
            restore_path(path, saved)
        except BaseException as failure:
            errors.append(failure)
    for directory in sorted(missing, key=lambda path: len(path.parts), reverse=True):
        try:
            inspected = inspect_path(directory)
            if inspected is not None and stat.S_ISDIR(inspected.st_mode) and not (immutable is not None and immutable.preserves(directory)):
                directory.rmdir()
        except BaseException as failure:
            errors.append(failure)
    if errors:
        message = "publication failed and rollback could not restore every path"
        raise BaseExceptionGroup(message, [error, *errors]) from error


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
    before = {path: before_image(path, required=path in required) for path in paths - immutable}
    parents = {parent for path in paths for parent in path.parents} | {root, *root.parents}
    missing = {parent for parent in parents if inspect_path(parent) is None}
    created = ImmutableFiles(immutable)
    try:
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
        raise
    return reloaded
