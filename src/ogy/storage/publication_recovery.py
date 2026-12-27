"""Durable undo and the single rollback implementation for v3 publication."""

from __future__ import annotations

import errno
import os
import stat
import tempfile
from dataclasses import dataclass, field
from io import BytesIO
from shutil import rmtree
from typing import TYPE_CHECKING, cast
lazy from os import stat_result
lazy from pathlib import Path

import any_yaml
from atomic_io import atomic_write_stream, fsync_directory, write_new_bytes
from content_digest import digest_bytes

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import record_data, validate_entry
from ogy.storage.documents import document_bytes
from ogy.storage.path_inspection import InspectionError
from ogy.storage.path_inspection import inspect_path as inspect_storage_path
from ogy.storage.publication_journal import ReloadRefusedError, UndoImage, UndoRecord, decode, forget_undo, journal_path, retain_undo
from ogy.storage.storage_lock import base_path, working_root
lazy from ogy.entries.model import Value

if TYPE_CHECKING:
    from collections.abc import Callable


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
                if inspect_path(Path(temporary.name), follow_symlinks=False) is None:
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
        write_new_bytes(witness, document_bytes(path, value))
        prepared = inspect_path(witness)
        if prepared is None:
            message = f"private witness disappeared before publication: {witness}"
            raise ReloadRefusedError(message)
        self.witnesses[path] = (prepared.st_dev, prepared.st_ino)
        self.persist()
        path.hardlink_to(witness)
        fsync_directory(path.parent)

    def remove_owned(self, path: Path, expected: tuple[int, int]) -> None:
        actual = inspect_path(path, follow_symlinks=False)
        if actual is None:
            return
        if (actual.st_dev, actual.st_ino) == expected:
            path.unlink()

    def preserves(self, directory: Path) -> bool:
        return any(path.is_relative_to(directory) and inspect_path(path, follow_symlinks=False) is not None for path in self.planned)


def inspect_path(path: Path, *, follow_symlinks: bool = True) -> stat_result | None:
    """Only genuine absence can discard a before-image or mark a directory as new."""
    try:
        return inspect_storage_path(path, follow_symlinks=follow_symlinks)
    except ValueError as error:
        message = f"publication inspection failed for {path}: {error}"
        raise ReloadRefusedError(message) from error


def listing(directory: Path) -> tuple[Path, ...] | None:
    """Only confirmed absence can stand in for an empty recovery directory."""
    try:
        try:
            entries = os.scandir(directory)
        except FileNotFoundError:
            return None
        with entries as found:
            return tuple(directory / entry.name for entry in found)
    except OSError as error:
        message = f"publication directory unavailable for {directory}: {error}"
        raise ReloadRefusedError(message) from error


def read_bytes(path: Path) -> bytes:
    """A failed recovery read names its path and never supplies absence or empty bytes."""
    try:
        return path.read_bytes()
    except OSError as error:
        message = f"publication content unavailable for {path}: {error}"
        raise ReloadRefusedError(message) from error


def before_image(path: Path, *, required: bool = False) -> tuple[bytes, int] | None:
    inspected = inspect_path(path)
    if inspected is None:
        if required:
            message = f"known publication target has no inspectable before-image: {path}"
            raise ReloadRefusedError(message)
        return None
    return read_bytes(path), stat.S_IMODE(inspected.st_mode)


def validate_destinations(root: Path, paths: set[Path]) -> None:
    """Refuse escapes and linked directory components below the canonical base before any mutation."""
    root = working_root(root)
    base = base_path(root).parent
    for path in sorted(paths):
        if not (path.is_relative_to(root) or path in {base, base_path(root)}) or ".." in path.relative_to(base).parts:
            message = f"destination outside canonical base: {path}"
            raise ReloadRefusedError(message)
        for parent in (path, *path.parents):
            inspected = inspect_path(parent, follow_symlinks=False)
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


def restore_path(path: Path, image: UndoImage) -> bool:
    """Restore only the recorded after-image; return whether a readable third value was kept."""
    live = before_image(path)
    content = None if live is None else live[0]
    before = None if image.before is None else image.before[0]
    if content == before:
        return False
    after = None if content is None else digest_bytes(content, length=64)
    if after != image.after:
        return True
    if image.before is None:
        path.unlink()
        fsync_directory(path.parent)
    else:
        data, mode = image.before
        atomic_write_stream(path, BytesIO(data), before_swap=lambda temporary: temporary.chmod(mode))
    return False


def remove_empty_directory(directory: Path) -> None:
    try:
        directory.rmdir()
    except OSError as failure:
        # Unowned children, including interrupted atomic-write files, must survive.
        if failure.errno not in {errno.ENOTEMPTY, errno.EEXIST}:
            raise


def rollback(
    root: Path, mutable: dict[Path, UndoImage], missing: set[Path], error: BaseException, immutable: ImmutableFiles
) -> tuple[str, ...]:
    errors: list[BaseException] = []
    kept: list[str] = []
    record = UndoRecord(dict(mutable), missing, immutable.planned, immutable.witnesses, set(immutable.directories.values()))
    for path, image in sorted(mutable.items()):
        try:
            validate_destinations(root, {path})
            preserved = restore_path(path, image)
        except BaseException as failure:
            failure.add_note(f"publication recovery unresolved: {path}")
            errors.append(failure)
            continue
        kept.extend([f"Recovery kept independent value: {path}"] if preserved else [])
        del record.mutable[path]
        # Retire each resolved path before touching the next: retries cannot replay it.
        retain_undo(root, record)
    for path, witness in sorted(immutable.witnesses.items(), key=lambda item: (item[0].parent.name == "content", str(item[0]))):
        try:
            validate_destinations(root, {path})
            if not retained_content(root, path):
                immutable.remove_owned(path, witness)
        except BaseException as failure:
            errors.append(failure)
    try:
        validate_destinations(root, {Path(temporary.name) for temporary in immutable.temporaries})
        immutable.cleanup(retry=True)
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
        message = "publication failed and rollback is unresolved: " + "; ".join(
            str(failure) + " " + " ".join(getattr(failure, "__notes__", ())) for failure in errors
        )
        raise BaseExceptionGroup(message + "\n" + "\n".join(kept), [error, *errors]) from error
    if inspect_path(journal_path(root)) is not None:
        forget_undo(journal_path(root))
    return tuple(kept)


def retained_content(root: Path, path: Path) -> bool:
    """An independently retained event keeps its referenced content, even an owned inode."""
    if path.parent != root / "history/content":
        return False
    for event in sorted(listing(root / "history/events") or ()):
        if event.suffix != ".yml":
            continue
        value = any_yaml.load_plain(read_bytes(event).decode("utf-8"))
        if not isinstance(value, dict):
            message = f"cannot inspect surviving history event: {event}"
            raise ReloadRefusedError(message)
        for side in ("before", "after"):
            references = value.get(side)
            if isinstance(references, dict):
                for address, ref in references.items():
                    if ref == path.stem and not live_reference(root, address, path.stem):
                        return True
    return False


def live_reference(root: Path, address: str, ref: str) -> bool:
    path = root / f"{address}.yml"
    validate_destinations(root, {path})
    live = before_image(path)
    if live is None:
        return False
    try:
        entry = validate_entry(cast("Value", any_yaml.load_plain(live[0].decode("utf-8"))))
    except ValueError, any_yaml.YAMLError:
        # Readable invalid content cannot satisfy the reference; the ordinary reader reports it.
        return False
    else:
        return fingerprint(record_data(entry)) == ref


def recover_publication(root: Path) -> tuple[str, ...]:
    """Retry unreadable work, retire resolved paths and preserve readable independent values."""
    try:
        root = working_root(root)
        journal = journal_path(root)
        if inspect_path(journal) is None:
            return ()
        record = decode(read_bytes(journal), journal)
        validate_destinations(root, record.paths())
        created = ImmutableFiles(record.planned, witnesses=record.witnesses)
        for name in sorted(record.directories):
            if inspect_path(name) is not None:
                rmtree(name)
        # Persist immutable cleanup evidence alongside only the still-unresolved mutable work.
        created.directories = {name: name for name in record.directories}
        return rollback(root, record.mutable, record.missing, ReloadRefusedError("interrupted publication"), created)
    except BaseExceptionGroup as error:
        raise ReloadRefusedError(str(error)) from error
    except (OSError, InspectionError) as error:
        message = f"publication recovery unavailable for {root}: {error}"
        raise ReloadRefusedError(message) from error
