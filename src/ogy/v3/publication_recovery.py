"""Durable undo and the single rollback implementation for v3 publication."""

from __future__ import annotations

import errno
import stat
import tempfile
from dataclasses import dataclass, field
from shutil import rmtree
from typing import TYPE_CHECKING, cast
lazy from os import stat_result
lazy from pathlib import Path

import any_yaml
from atomic_io import atomic_write_bytes, fsync_directory, write_new_bytes

from ogy.v3.model import Record, Value
from ogy.v3.path_inspection import inspect_path as inspect_storage_path
from ogy.v3.storage_lock import base_path, lock_path, working_root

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
    persist: Callable[[], None] = field(default=lambda: None)

    def prepare(self) -> None:
        """Allocate same-filesystem witnesses before retaining undo or touching live files."""
        for parent in sorted({path.parent for path in self.planned}):
            parent.mkdir(parents=True, exist_ok=True)
            temporary = tempfile.TemporaryDirectory(prefix=".ogy-v3-owned-", dir=parent, delete=False)
            self.temporaries.append(temporary)
            self.directories[parent] = Path(temporary.name)

    def create(self, path: Path, value: Value) -> None:
        witness = self.directories[path.parent] / f"{len(self.witnesses)}.tmp"
        write_new_bytes(witness, any_yaml.dump(value).encode("utf-8"))
        prepared = inspect_path(witness)
        if prepared is None:
            message = f"private witness disappeared before publication: {witness}"
            raise ReloadRefusedError(message)
        self.witnesses[path] = (prepared.st_dev, prepared.st_ino)
        self.persist()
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


def validate_destinations(root: Path, paths: set[Path]) -> None:
    """Refuse escapes and linked directory components below the canonical base before any mutation."""
    root = working_root(root)
    base = base_path(root).parent
    for path in sorted(paths):
        if not path.is_relative_to(base) or ".." in path.relative_to(base).parts:
            message = f"destination outside canonical base: {path}"
            raise ReloadRefusedError(message)
        for parent in (path, *path.parents):
            inspected = inspect_storage_path(parent, follow_symlinks=False)
            if inspected is not None and stat.S_ISLNK(inspected.st_mode):
                message = f"destination must not traverse a symlink: {parent}"
                raise ReloadRefusedError(message)
            if (parent != path or parent == base) and inspected is not None and not stat.S_ISDIR(inspected.st_mode):
                message = f"destination ancestor is not a directory: {parent}"
                raise ReloadRefusedError(message)
            if parent == base:
                break
        if not path.resolve().is_relative_to(base):
            message = f"destination outside canonical base: {path}"
            raise ReloadRefusedError(message)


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


def remove_empty_directory(directory: Path) -> None:
    try:
        directory.rmdir()
    except OSError as failure:
        # Unowned children, including interrupted atomic-write files, must survive.
        if failure.errno not in {errno.ENOTEMPTY, errno.EEXIST}:
            raise


def rollback(
    root: Path, before: dict[Path, tuple[bytes, int] | None], missing: set[Path], error: BaseException, immutable: ImmutableFiles
) -> None:
    errors = []
    for path, witness in immutable.witnesses.items():
        try:
            validate_destinations(root, {path})
            immutable.remove_owned(path, witness)
        except BaseException as failure:
            errors.append(failure)
    try:
        validate_destinations(root, {Path(temporary.name) for temporary in immutable.temporaries})
        immutable.cleanup(retry=True)
    except BaseException as failure:
        errors.append(failure)
    for path, saved in before.items():
        try:
            validate_destinations(root, {path})
            restore_path(path, saved)
        except BaseException as failure:
            errors.append(failure)
    for directory in sorted(missing, key=lambda path: (len(path.parts), str(path)), reverse=True):
        try:
            validate_destinations(root, {directory})
            inspected = inspect_path(directory)
            if inspected is not None and stat.S_ISDIR(inspected.st_mode) and not immutable.preserves(directory):
                remove_empty_directory(directory)
        except BaseException as failure:
            errors.append(failure)
    if errors:
        message = "publication failed and rollback could not restore every path"
        raise BaseExceptionGroup(message, [error, *errors]) from error


def journal_path(root: Path) -> Path:
    return lock_path(root).with_suffix(".undo")


def retain_undo(root: Path, before: dict[Path, tuple[bytes, int] | None], missing: set[Path], created: ImmutableFiles) -> None:
    validate_destinations(root, set(before) | missing | created.planned | set(created.directories.values()))
    value: Value = {
        "before": {str(path): None if saved is None else {"bytes": saved[0].hex(), "mode": saved[1]} for path, saved in before.items()},
        "missing": [str(path) for path in sorted(missing)],
        "planned": [str(path) for path in sorted(created.planned)],
        "witnesses": {str(path): {"dev": dev, "ino": ino} for path, (dev, ino) in created.witnesses.items()},
        "directories": [str(path) for path in created.directories.values()],
    }
    atomic_write_bytes(journal_path(root), any_yaml.dump(value).encode("utf-8"))


def forget_undo(journal: Path) -> None:
    journal.unlink()
    fsync_directory(journal.parent)


def recover_publication(root: Path) -> None:
    """Under the base lock, finish the same rollback after an uncatchable process exit.

    The undo file is installed before live writes and removed only after verification.
    Keep it until every restoration succeeds, so recovery itself can be interrupted.
    """
    root = working_root(root)
    journal = journal_path(root)
    if inspect_path(journal) is None:
        return
    raw = any_yaml.load_plain(journal.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        message = "publication undo record is not a mapping"
        raise ReloadRefusedError(message)
    saved = Record(cast("dict[str, Value]", raw))
    before = {}
    for name, value in saved.child("before").data.items():
        if value is None:
            before[Path(name)] = None
        else:
            item = saved.child("before").child(name)
            mode = item.value("mode")
            if not isinstance(mode, int):
                message = "publication undo record has no file mode"
                raise ReloadRefusedError(message)
            before[Path(name)] = (bytes.fromhex(item.text("bytes")), mode)
    created = ImmutableFiles({Path(name) for name in saved.strings("planned")})
    for name, value in saved.mapping("witnesses").items():
        dev, ino = value.value("dev"), value.value("ino")
        if not isinstance(dev, int) or not isinstance(ino, int):
            message = "publication undo record has no ownership witness"
            raise ReloadRefusedError(message)
        created.witnesses[Path(name)] = (dev, ino)
    missing = {Path(name) for name in saved.strings("missing")}
    directories = {Path(name) for name in saved.strings("directories")}
    validate_destinations(root, set(before) | created.planned | created.witnesses.keys() | missing | directories)
    # Witness directories must go before the missing publication directories can be removed.
    for name in sorted(directories):
        if inspect_path(name) is not None:
            rmtree(name)
    rollback(root, before, missing, ReloadRefusedError("interrupted publication"), created)
    forget_undo(journal)
