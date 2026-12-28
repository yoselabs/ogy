from __future__ import annotations

import fcntl
import os
import pwd
import re
import secrets
import stat
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from pathlib import Path
from time import monotonic, time
from typing import TYPE_CHECKING

from content_digest import digest
from process_lock import LockHeldError, ProcessLock, holder

from ogy.storage.path_inspection import base_path, document_root, inspect_path, physical_path, refuse_legacy

if TYPE_CHECKING:
    from collections.abc import Generator


class BusyError(OSError):
    pass


IDENTITY_ATTEMPTS = 8
DEFAULT_PRUNE_AGE_SECONDS = 86400


def verified_lock(path: Path, label: str, *, timeout: float | None = 0.0) -> ProcessLock:
    began = monotonic()
    for _ in range(IDENTITY_ATTEMPTS):
        nonce = secrets.token_hex(32)
        remaining = None if timeout is None else max(0.0, timeout - (monotonic() - began))
        lock = ProcessLock.acquire_exclusive(path, label=label, meta={"nonce": nonce}, timeout=remaining, create_parent=False)
        try:
            record = holder(path)
            if record is not None and record.pid == os.getpid() and record.meta.get("nonce") == nonce:
                return lock
        except BaseException:
            lock.release()
            raise
        lock.release()
    message = f"base busy: lock identity kept changing at {path}; retry after pruning finishes"
    raise BusyError(message)


def working_root(root: Path, repository: Path | None = None) -> Path:
    repository = repository.resolve() if repository is not None else None
    requested = repository / root if repository is not None else root
    identity = physical_path(requested)
    if repository is not None and not identity.is_relative_to(repository):
        message = f"snapshot target outside repository: {requested}"
        raise ValueError(message)
    identity = document_root(identity)
    if repository is not None and any(not path.resolve().is_relative_to(repository) for path in (identity, base_path(identity))):
        message = f"snapshot target outside repository: {identity}"
        raise ValueError(message)
    metadata = inspect_path(identity, follow_symlinks=False)
    if metadata is not None and stat.S_ISLNK(metadata.st_mode):
        message = f"document root must not be redirected by a symlink: {identity}"
        raise ValueError(message)
    for directory in identity.parents:
        if directory.name == "entries":
            message = f"nested base root {identity} is inside document root {directory}"
            raise ValueError(message)
        if directory.name == "base.yml":
            message = f"base directory {directory} takes the name of the envelope file of the base above it"
            raise ValueError(message)
    if inspect_path(established_lock_path(identity.parent).with_suffix(".undo"), follow_symlinks=False) is not None:
        message = f"{identity.parent}: recover with the previous ogy binary first, then move the documents into {identity}/"
        raise ValueError(message)
    if inspect_path(established_lock_path(identity).with_suffix(".undo"), follow_symlinks=False) is None:
        refuse_legacy(identity, lambda path: inspect_path(path, follow_symlinks=False) is not None)
    refuse_overlapping_descendants(identity)
    return identity


def refuse_overlapping_descendants(identity: Path) -> None:
    metadata = inspect_path(identity, follow_symlinks=False)
    if metadata is None or not stat.S_ISDIR(metadata.st_mode):
        return
    pending = [identity]
    while pending:
        directory = pending.pop()
        with os.scandir(directory) as entries:
            for entry in entries:
                if stat.S_ISDIR(entry.stat(follow_symlinks=False).st_mode):
                    path = directory / entry.name
                    if entry.name == "entries":
                        message = f"nested base document root {path} is inside document root {identity}"
                        raise ValueError(message)
                    pending.append(path)


def lock_home() -> Path:
    override = os.environ.get("OGY_V3_LOCK_HOME")
    if override is not None:
        path = Path(override)
        if not path.is_absolute() or ".." in path.parts or str(path) != override:
            message = "OGY_V3_LOCK_HOME must be a non-empty, absolute, normalized path (no '..')"
            raise ValueError(message)
        return path
    return Path(pwd.getpwuid(os.getuid()).pw_dir) / ".cache" / "ogy" / "v3-locks"


def lock_path(root: Path) -> Path:
    return established_lock_path(working_root(root))


def established_lock_path(root: Path) -> Path:
    return lock_home() / f"{digest(root.as_posix(), length=64)}.lock"


def registration_needed(root: Path, path: Path) -> bool:
    return inspect_path(base_path(root), follow_symlinks=False) is None or inspect_path(path.with_suffix(".undo")) is not None


@contextmanager
def flock_lock(path: Path, *, shared: bool = True) -> Generator[os.stat_result]:
    for _ in range(IDENTITY_ATTEMPTS):
        fd = os.open(path, os.O_RDWR | os.O_CREAT if shared else os.O_RDONLY, 0o600)
        try:
            try:
                fcntl.flock(fd, (fcntl.LOCK_SH if shared else fcntl.LOCK_EX) | fcntl.LOCK_NB)
            except BlockingIOError as error:
                record = holder(path)
                raise LockHeldError(path, record.pid if record else None, record) from error
            opened = os.fstat(fd)
            current = inspect_path(path)
            if current is None or (opened.st_dev, opened.st_ino) != (current.st_dev, current.st_ino):
                continue
            yield opened
            return
        finally:
            os.close(fd)
    message = f"base busy: lock identity kept changing at {path}; retry after pruning finishes"
    raise BusyError(message)


def base_locks(root: Path, path: Path, label: str, *, shared: bool) -> ExitStack:
    with ExitStack() as locks:
        if shared and not registration_needed(root, path):
            locks.enter_context(flock_lock(path))
            if not registration_needed(root, path):
                return locks.pop_all()
            locks.close()
        locks.enter_context(verified_lock(path, label))
        return locks.pop_all()


def prepare_home(path: Path, *, create: bool = True) -> None:
    home = Path(pwd.getpwuid(os.getuid()).pw_dir)
    directories = [path]
    if path.is_relative_to(home):
        directories = [
            home,
            *(parent for parent in reversed(path.parents) if parent.is_relative_to(home) and parent != home),
            path,
        ]
    for directory in directories:
        if create:
            directory.mkdir(mode=0o700, exist_ok=True)
        metadata = inspect_path(directory, follow_symlinks=False)
        mask = 0o077 if directory == path else 0o022
        if (
            metadata is None
            or not stat.S_ISDIR(metadata.st_mode)
            or metadata.st_uid != os.getuid()
            or stat.S_IMODE(metadata.st_mode) & mask
        ):
            message = f"lock metadata directory is not owned and protected: {directory}"
            raise OSError(message)


def acquire(root: Path, label: str, *, shared: bool = False) -> ExitStack:
    lock_home()
    root = working_root(root)
    path = established_lock_path(root)
    prepare_home(path.parent)
    try:
        with ExitStack() as locks:
            locks.enter_context(base_locks(root, path, label, shared=shared))
            if registration_needed(root, path):
                locks.enter_context(verified_lock(path.with_name("registration.lock"), label, timeout=None))
            working_root(root)
            return locks.pop_all()
    except LockHeldError as error:
        message = f"base busy: another reader or writer holds {error.path}; retry after it finishes"
        raise BusyError(message) from error


@contextmanager
def reading(root: Path) -> Generator[None]:
    with acquire(root, "ogy v3 read", shared=True):
        yield


@dataclass
class PruneResult:
    """Counts of recognized files inspected and their outcomes (eligible includes dry runs)."""

    scanned: int = 0
    eligible: int = 0
    removed: int = 0
    fresh: int = 0
    busy: int = 0
    changed: int = 0


def prune(*, min_age_seconds: float = DEFAULT_PRUNE_AGE_SECONDS, dry_run: bool = False) -> PruneResult:
    if not 0 <= min_age_seconds < float("inf"):
        message = "minimum lock age must be finite and nonnegative"
        raise ValueError(message)
    directory = lock_home()
    if dry_run and inspect_path(directory, follow_symlinks=False) is None:
        return PruneResult()
    prepare_home(directory, create=not dry_run)
    cutoff = time() - min_age_seconds
    result = PruneResult()
    with os.scandir(directory) as entries:
        for entry in entries:
            if not re.fullmatch(r"(?:registration\.lock|[0-9a-f]{64}\.lock)", entry.name):
                continue
            path = directory / entry.name
            before = inspect_path(path, follow_symlinks=False)
            if before is None or not stat.S_ISREG(before.st_mode):
                continue
            result.scanned += 1
            if before.st_mtime > cutoff:
                result.fresh += 1
                continue
            try:
                with flock_lock(path, shared=False) as opened:
                    if (before.st_dev, before.st_ino) != (opened.st_dev, opened.st_ino):
                        result.changed += 1
                        continue
                    result.eligible += 1
                    if not dry_run:
                        path.unlink()
                        result.removed += 1
            except LockHeldError, BusyError:
                result.busy += 1
            except FileNotFoundError:
                result.changed += 1
    return result
