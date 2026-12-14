"""One process-independent lock for every working-copy reader and writer of a base."""

from __future__ import annotations

import os
import stat
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

from content_digest import digest
from process_lock import LockHeldError, ProcessLock

if TYPE_CHECKING:
    from collections.abc import Generator


class BusyError(OSError):
    """A working-copy operation already holds this base's lock; retry after it finishes."""


def lock_path(root: Path) -> Path:
    """POSIX system metadata, independent of TMPDIR/TEMP/TMP and retained until OS cleanup.

    ProcessLock is POSIX-only. Never unlink a released inode that a contender may have opened.
    A failed bootstrap creates no metadata or speculative directories in the base's tree.
    """
    return Path("/tmp/ogy-v3-locks") / f"{digest(root.resolve().as_posix(), length=64)}.lock"


def acquire(root: Path, label: str) -> ProcessLock:
    path = lock_path(root)
    path.parent.mkdir(mode=0o700, exist_ok=True)
    metadata = path.parent.lstat()
    if not stat.S_ISDIR(metadata.st_mode) or metadata.st_uid != os.getuid() or stat.S_IMODE(metadata.st_mode) & 0o022:
        message = f"lock metadata directory is not owned and protected: {path.parent}"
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
