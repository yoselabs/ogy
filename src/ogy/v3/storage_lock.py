"""One process-independent lock for every working-copy reader and writer of a base."""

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

import any_yaml
from content_digest import digest
from process_lock import LockHeldError, ProcessLock, holder

from ogy.v3.model import KINDS, text_matches
from ogy.v3.path_inspection import HISTORY_DIRECTORY, HISTORY_GROUPS, InspectionError, base_path, inspect_path

if TYPE_CHECKING:
    from collections.abc import Callable, Generator, Mapping
    from collections.abc import Set as AbstractSet

    from ogy.v3.model import Value


class BusyError(OSError):
    """A working-copy operation already holds this base's lock; retry after it finishes."""


IDENTITY_ATTEMPTS = 8
PARENT_CANDIDATE_LIMIT = 64
DEFAULT_PRUNE_AGE_SECONDS = 86400  # one day: the one default for the API, the parser and its help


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
        if not format_marker(data):
            return None
    return layout_root(directory)


def format_marker(value: object) -> bool:
    """Recognize regular format-file data without changing non-regular marker reservation."""
    return isinstance(value, dict) and "format" in value


def layout_root(directory: Path, directories: AbstractSet[Path] = frozenset()) -> Path:
    """Apply a format file's layout to existing and planned directories."""
    entries = directory / "entries"
    inspected = inspect_path(entries, follow_symlinks=False)
    return entries if entries in directories or (inspected is not None and stat.S_ISDIR(inspected.st_mode)) else directory


def shape_children(directory: Path) -> Generator[tuple[str, int]]:
    """Unrelated siblings may be unavailable; the parent probe never owns their contents."""
    try:
        with os.scandir(directory) as entries:
            for entry in entries:
                try:
                    metadata = inspect_path(directory / entry.name, follow_symlinks=False)
                except InspectionError:
                    continue
                if metadata is not None:
                    yield entry.name, metadata.st_mode
    except OSError:
        return


def parent_candidates(parent: Path) -> Generator[Path]:
    """Discover only regular direct entries and history records, without link traversal."""
    for name, mode in sorted(shape_children(parent)):
        if not stat.S_ISDIR(mode):
            continue
        if name == HISTORY_DIRECTORY:
            for group, group_mode in sorted(shape_children(parent / name)):
                if group in HISTORY_GROUPS and stat.S_ISDIR(group_mode):
                    for child, child_mode in sorted(shape_children(parent / name / group)):
                        if child.endswith(".yml") and stat.S_ISREG(child_mode):
                            yield parent / name / group / child
        elif name in KINDS:
            for child, child_mode in sorted(shape_children(parent / name)):
                if child.endswith(".yml") and text_matches(child[:-4], "id") and stat.S_ISREG(child_mode):
                    yield parent / name / child


def parent_has_documents(parent: Path, decode: Callable[[Path, Path], bool]) -> bool:
    """Allow after 64 unrelated candidates: sibling contents never impose unbounded reads."""
    for index, path in enumerate(parent_candidates(parent)):
        if index == PARENT_CANDIDATE_LIMIT:
            break
        if decode(path, parent):
            return True
    return False


def validate_publication_root(
    root: Path,
    changes: Mapping[Path, Value],
    decode: Callable[[Path, Path], bool],
) -> None:
    """Refuse a publication whose resulting layout would rename the locked root."""
    envelope = base_path(root)
    marked = format_marker(changes[envelope]) if envelope in changes else marked_root(envelope.parent) is not None
    if not marked:
        return
    parent = envelope.parent
    pending = inspect_path(established_lock_path(parent).with_suffix(".undo"), follow_symlinks=False) is not None
    first = envelope in changes and inspect_path(envelope, follow_symlinks=False) is None
    if parent != root and (pending or marked_root(parent) == parent or (first and parent_has_documents(parent, decode))):
        message = (
            f"{root}: ambiguous layout: envelope in parent {parent} would conceal existing parent base documents; "
            "publish through the existing base after resolving the conflicting entries/ layout"
        )
        raise ValueError(message)
    directories = {root} | {parent for path in changes for parent in path.parents}
    if layout_root(envelope.parent, directories) != root:
        message = (
            f"{root}: ambiguous layout: entries/ exists or will be created beside a direct base; "
            "publication would change the locked root; remove it only if it is empty or holds only temporary "
            "atomic-write residue; otherwise move it aside before publishing"
        )
        raise ValueError(message)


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
    split contenders. Only a verified holder may unlink; acquirers verify fd identity
    or a writer nonce at the pathname before entering (including pre-opened contenders).
    Failed bootstraps leave no metadata or speculative directories in the base's tree.
    """
    return established_lock_path(working_root(root))


def established_lock_path(root: Path) -> Path:
    """The lock pathname of a root that `working_root` already established (one boundary scan, not two)."""
    return lock_home() / f"{digest(root.as_posix(), length=64)}.lock"


def registration_needed(root: Path, path: Path) -> bool:
    """Recovery may remove a first-save marker, so retained undo reserves its boundary."""
    return marked_root(base_path(root).parent) != root or inspect_path(path.with_suffix(".undo")) is not None


@contextmanager
def flock_lock(path: Path, *, shared: bool = True) -> Generator[os.stat_result]:
    """Supply shared mode and a read-only exclusive probe missing from shelf (ogy-sjk4v).

    Shared holders write no record; fd identity replaces the writer's nonce check.
    Each open owns its lock independently, including nested reads in one process.
    """
    for _ in range(IDENTITY_ATTEMPTS):
        fd = os.open(path, os.O_RDWR | os.O_CREAT if shared else os.O_RDONLY, 0o600)  # non-inheritable (PEP 446)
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
    """Keep recovery exclusive; established reads share the original writer inode."""
    with ExitStack() as locks:
        if shared and not registration_needed(root, path):
            locks.enter_context(flock_lock(path))
            # A writer may have left undo after discovery. Release SH before trying EX;
            # never wait or upgrade a shared descriptor, which could deadlock readers.
            if not registration_needed(root, path):
                return locks.pop_all()
            locks.close()
        locks.enter_context(verified_lock(path, label))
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
    path = established_lock_path(root)
    prepare_home(path.parent)
    try:
        with ExitStack() as locks:
            locks.enter_context(base_locks(root, path, label, shared=shared))
            # First-save recovery can remove an already-published marker; reserve its boundary too.
            if registration_needed(root, path):
                locks.enter_context(verified_lock(path.with_name("registration.lock"), label, timeout=None))
            # A contender may have registered a containing base since our first boundary scan.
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
    """Reclaim old unheld lock metadata, streaming the namespace and retaining undo.

    Both modes compare a read-only exclusive probe's descriptor with the original
    age sample. Dry runs preserve records but can transiently make commands busy.
    No active holder is broken; pre-opened contenders must verify pathname identity.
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
