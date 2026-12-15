"""One process-independent lock for every working-copy reader and writer of a base."""

from __future__ import annotations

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

import any_yaml
from content_digest import digest
from process_lock import LockHeldError, ProcessLock, holder, probe

from ogy.v3.path_inspection import base_path, inspect_path

if TYPE_CHECKING:
    from collections.abc import Generator


class BusyError(OSError):
    """A working-copy operation already holds this base's lock; retry after it finishes."""


READER_SLOTS = 32
GATE_TIMEOUT = 1.0
IDENTITY_ATTEMPTS = 8


def verified_lock(path: Path, label: str, *, timeout: float | None = 0.0) -> ProcessLock:
    """Keep ownership only when the pathname still names the inode we locked.

    Every contender must use this handshake before entering protected work. A pruner
    may unlink while holding a verified lock; pre-opened contenders then retry rather
    than entering on the orphaned inode. Old binaries must exit before pruning starts.
    """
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


def marked_root(directory: Path) -> Path | None:
    """Distinguish the existing format file from an ordinary entry named base.yml."""
    marker = directory / "base.yml"
    metadata = inspect_path(marker, follow_symlinks=False)
    if metadata is None:
        return None
    # Reserve a non-regular marker's scope without reading through a link.
    if stat.S_ISREG(metadata.st_mode):
        try:
            data = any_yaml.load_plain(marker.read_text(encoding="utf-8"))
        except (UnicodeError, any_yaml.YAMLError) as error:
            message = f"cannot establish base boundary from format file: {marker}: {error}"
            raise ValueError(message) from error
        if not isinstance(data, dict) or "format" not in data:
            return None
    entries = directory / "entries"
    inspected = inspect_path(entries, follow_symlinks=False)
    return entries if inspected is not None and stat.S_ISDIR(inspected.st_mode) else directory


def working_root(root: Path, repository: Path | None = None) -> Path:
    """Return one physical base identity; refuse overlapping marked working copies."""
    requested = repository / root if repository is not None else root
    try:
        identity = requested.resolve(strict=True)
    except FileNotFoundError:
        # Only unresolved paths need an absence probe; existing roots are classified under the lock.
        inspect_path(requested)
        identity = requested.resolve()
    # The entries layout owns its sibling envelope, so inspect its parent too.
    for directory in (identity, *identity.parents):
        other = marked_root(directory)
        if other is not None and other != identity and (identity.is_relative_to(other) or other.is_relative_to(identity)):
            message = f"nested base roots overlap: {identity} and {other}"
            raise ValueError(message)
    pending = [identity]
    while pending:
        directory = pending.pop()
        metadata = inspect_path(directory, follow_symlinks=False)
        if metadata is None or not stat.S_ISDIR(metadata.st_mode):
            continue
        with os.scandir(directory) as entries:
            for entry in entries:
                path = directory / entry.name
                metadata = inspect_path(path, follow_symlinks=False)
                if metadata is None:
                    message = f"cannot establish base boundary; path disappeared: {path}"
                    raise ValueError(message)
                if stat.S_ISDIR(metadata.st_mode):
                    pending.append(path)
                elif entry.name == "base.yml" and directory != base_path(identity).parent and marked_root(directory) is not None:
                    message = f"nested base inside working copy: {directory}"
                    raise ValueError(message)
    return identity


def lock_home() -> Path:
    """Use an explicit namespace or the OS account's stable metadata directory."""
    override = os.environ.get("OGY_V3_LOCK_HOME")
    if override is not None:
        path = Path(override)
        if not path.is_absolute() or ".." in path.parts or str(path) != override:
            message = "OGY_V3_LOCK_HOME must be a non-empty, absolute, normalized path (no '..')"
            raise ValueError(message)
        return path
    return Path(pwd.getpwuid(os.getuid()).pw_dir) / ".cache" / "ogy" / "v3-locks"


def lock_path(root: Path) -> Path:
    """Stable per-account cache metadata, unless an explicit lock namespace is selected.

    Use the OS account home so differing HOME, XDG and temporary-directory settings cannot
    split contenders. Only a verified holder may unlink; every acquirer verifies its nonce
    at the pathname before entering protected work (including pre-opened contenders).
    Failed bootstraps leave no metadata or speculative directories in the base's tree.
    """
    return lock_home() / f"{digest(working_root(root).as_posix(), length=64)}.lock"


def registration_needed(root: Path, path: Path) -> bool:
    """Recovery may remove a first-save marker, so retained undo reserves its boundary."""
    return marked_root(base_path(root).parent) != root or inspect_path(path.with_suffix(".undo")) is not None


def base_locks(root: Path, path: Path, label: str, *, shared: bool) -> ExitStack:
    """Reserve one reader slot or exclude every reader while retaining the writer lock."""
    with ExitStack() as locks:
        if not shared:
            locks.enter_context(verified_lock(path, label))
        with (
            verified_lock(path.with_suffix(".gate"), label, timeout=GATE_TIMEOUT),
            ExitStack() as probe,
        ):
            if shared:
                probe.enter_context(verified_lock(path, label))
                # Check under the gate and writer probe: a dead writer may have left undo
                # since discovery. Recovery is a mutation and must retain exclusive ownership.
                shared = not registration_needed(root, path)
                if not shared:
                    locks.enter_context(probe.pop_all())
            with ExitStack() as slots:
                for index in range(READER_SLOTS):
                    try:
                        slot = verified_lock(path.with_suffix(f".read-{index}"), label)
                    except LockHeldError:
                        if shared:
                            continue
                        raise
                    if shared:
                        locks.enter_context(slot)
                        break
                    slots.enter_context(slot)
                else:
                    if shared:
                        raise LockHeldError(path, None)
        # Admission cleanup can fail too; retain slot ownership until both exits succeed.
        return locks.pop_all()


def prepare_home(path: Path, *, create: bool = True) -> None:
    """Create and validate the private metadata directory and its account-owned parents."""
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
    lock_home()  # Refuse unstable metadata identity before inspecting the base.
    root = working_root(root)
    path = lock_path(root)
    prepare_home(path.parent)
    with ExitStack() as locks:
        try:
            locks.enter_context(base_locks(root, path, label, shared=shared))
        except LockHeldError as error:
            # Keep the public busy path stable; gate and slots are protocol details.
            raise LockHeldError(path, error.pid, error.holder) from error
        # First-save recovery can remove an already-published marker; reserve its boundary too.
        if registration_needed(root, path):
            locks.enter_context(verified_lock(path.with_name("registration.lock"), label, timeout=None))
        # A contender may have registered a containing base since our first boundary scan.
        working_root(root)
        return locks.pop_all()


@contextmanager
def reading(root: Path) -> Generator[None]:
    try:
        lock = acquire(root, "ogy v3 read", shared=True)
    except LockHeldError as error:
        message = f"base busy: another reader or writer holds {error.path}; retry after it finishes"
        raise BusyError(message) from error
    with lock:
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


def prune(*, min_age_seconds: float = 86400, dry_run: bool = False) -> PruneResult:
    """Reclaim old unheld lock metadata, streaming the namespace and retaining undo.

    Age is sampled before acquisition, which itself refreshes the holder record's
    mtime. Dry runs only probe ownership and leave records untouched. No active holder is
    broken; a pre-opened contender must pass verified_lock before it enters work.
    """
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
            if not re.fullmatch(r"(?:registration\.lock|[0-9a-f]{64}\.(?:lock|gate|read-(?:[0-9]|[12][0-9]|3[01])))", entry.name):
                continue
            path = directory / entry.name
            before = inspect_path(path, follow_symlinks=False)
            if before is None or not stat.S_ISREG(before.st_mode):
                continue
            result.scanned += 1
            if before.st_mtime > cutoff:
                result.fresh += 1
                continue
            if dry_run:
                if probe(path).held:
                    result.busy += 1
                else:
                    result.eligible += 1
                continue
            try:
                with verified_lock(path, "ogy v3 locks prune"):
                    after = inspect_path(path, follow_symlinks=False)
                    if after is None or (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino):
                        result.changed += 1
                        continue
                    result.eligible += 1
                    path.unlink()
                    result.removed += 1
            except LockHeldError, BusyError:
                result.busy += 1
    return result
