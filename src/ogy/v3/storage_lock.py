"""One process-independent lock for every working-copy reader and writer of a base."""

from __future__ import annotations

import os
import pwd
import stat
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

from content_digest import digest
from process_lock import LockHeldError, ProcessLock

from ogy.v3.path_inspection import inspect_path

if TYPE_CHECKING:
    from collections.abc import Generator


class BusyError(OSError):
    """A working-copy operation already holds this base's lock; retry after it finishes."""


def base_path(root: Path) -> Path:
    return root.parent / "base.yml" if root.name == "entries" else root / "base.yml"


def working_root(root: Path, repository: Path | None = None) -> Path:
    """One physical identity, resolving symlinks before their following parent components."""
    requested = repository / root if repository is not None else root
    try:
        return requested.resolve(strict=True)
    except FileNotFoundError:
        # Only unresolved paths need an absence probe; existing roots are classified under the lock.
        inspect_path(requested)
        return requested.resolve()


def lock_path(root: Path) -> Path:
    """Stable per-account cache metadata, independent of process environment settings.

    Use the OS account home so differing HOME, XDG and temporary-directory settings cannot
    split contenders. Never unlink a released inode that another contender may have opened.
    Failed bootstraps leave no metadata or speculative directories in the base's tree.
    """
    home = Path(pwd.getpwuid(os.getuid()).pw_dir)
    return home / ".cache" / "ogy" / "v3-locks" / f"{digest(working_root(root).as_posix(), length=64)}.lock"


def acquire(root: Path, label: str) -> ProcessLock:
    path = lock_path(root)
    home = Path(pwd.getpwuid(os.getuid()).pw_dir)
    directories = [path.parent]
    if path.parent.is_relative_to(home):
        directories = [
            home,
            *(parent for parent in reversed(path.parent.parents) if parent.is_relative_to(home) and parent != home),
            path.parent,
        ]
    for directory in directories:
        directory.mkdir(mode=0o700, exist_ok=True)
        metadata = inspect_path(directory, follow_symlinks=False)
        mask = 0o077 if directory == path.parent else 0o022
        if (
            metadata is None
            or not stat.S_ISDIR(metadata.st_mode)
            or metadata.st_uid != os.getuid()
            or stat.S_IMODE(metadata.st_mode) & mask
        ):
            message = f"lock metadata directory is not owned and protected: {directory}"
            raise OSError(message)
    return ProcessLock.acquire_exclusive(path, label=label, create_parent=False)


@contextmanager
def reading(root: Path) -> Generator[None]:
    try:
        lock = acquire(root, "ogy v3 read")
    except LockHeldError as error:
        message = f"base busy: another reader or writer holds {error.path}; retry after it finishes"
        raise BusyError(message) from error
    with lock:
        yield
