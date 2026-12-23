"""Explicit storage classification, shared by discovery and publication."""

from __future__ import annotations

import errno
import json
import stat
from typing import TYPE_CHECKING

from ogy.entries.schema import KINDS
from ogy.events.history_keys import HISTORY_DIRECTORY

if TYPE_CHECKING:
    from collections.abc import Callable
    from os import stat_result
    from pathlib import Path


class MissingRootError(ValueError):
    """The entry directory is absent or not a directory: the caller named the wrong place, the base is not corrupt."""


class InspectionError(ValueError):
    """Storage metadata could not establish presence or genuine absence."""


def classify_root(root: Path, *, bootstrap: bool) -> bool:
    """Only a genuinely absent bootstrap root can have no entries."""
    inspected = inspect_path(root)
    if inspected is None and bootstrap:
        return False
    if inspected is None or not stat.S_ISDIR(inspected.st_mode):
        message = (
            f"entry directory unavailable: {root} was not found; pass the knowledge base directory "
            "(the one holding base.yml and entries/) as the last argument, for example `docs/kb`"
        )
        raise MissingRootError(message)
    return True


def read_document(path: Path) -> bytes:
    """Read selected regular targets only; containment is checked before following file links."""
    inspected = inspect_path(path)
    if inspected is not None and stat.S_ISDIR(inspected.st_mode):
        raise IsADirectoryError(errno.EISDIR, "Is a directory", str(path))
    if inspected is None or not stat.S_ISREG(inspected.st_mode):
        message = f"snapshot document {path} is not a regular file"
        raise ValueError(message)
    return path.read_bytes()


def discovery_error(error: OSError) -> None:
    message = f"snapshot discovery failed: {error}"
    raise ValueError(message) from error


def base_path(root: Path) -> Path:
    return root.parent / "base.yml"


def physical_path(path: Path) -> Path:
    """Resolve aliases while refusing dangling links instead of treating them as absent."""
    try:
        return path.resolve(strict=True)
    except FileNotFoundError:
        for component in (path, *path.parents):
            inspect_path(component)
        return path.resolve()


def entry_path(root: Path, address: str) -> Path:
    return root / f"{address}.yml"


def inspect_path(path: Path, *, follow_symlinks: bool = True) -> stat_result | None:
    """Return metadata or confirmed absence; never conceal an inspection failure."""
    try:
        try:
            return path.stat() if follow_symlinks else path.lstat()
        except FileNotFoundError:
            if not follow_symlinks:
                return None
            try:
                path.lstat()
            except FileNotFoundError:
                return None
    except OSError as error:
        message = f"storage inspection failed for {path}: {error}"
        raise InspectionError(message) from error
    message = f"storage path cannot be inspected: {path}"
    raise InspectionError(message)


def document_root(path: Path) -> Path:
    """The directory boundary accepts a base or its reserved document-root spelling."""
    root = path if path.name == "entries" else path / "entries"
    if root.parent.name == "entries":
        message = f"{root}: entries is reserved for document roots; a base cannot be named entries"
        raise ValueError(message)
    return root


def refuse_legacy(root: Path, exists: Callable[[Path], bool]) -> None:
    """Fixed metadata probes refuse missing storage without reading speculative content."""
    if exists(root):
        return
    base = root.parent
    remedy = (
        f"if these are v3 documents move them and their history into {root}/ "
        "(all history, verified, old writers stopped first); keep base.yml beside entries/"
    )
    for child in (base / "base.yml", base / HISTORY_DIRECTORY):
        if exists(child):
            message = f"{base}: legacy v3 base or unavailable document storage at {child}; {remedy}"
            raise ValueError(message)
    for kind in sorted(KINDS):
        child = base / kind
        if exists(child):
            message = (
                f"{base}: the directory {child} sits where a new base would be created; "
                f"{remedy}; otherwise create {root}/ yourself or choose another directory"
            )
            raise ValueError(message)


def stray_files(root: Path, repository: Path) -> tuple[str, ...]:
    """Files in a base that are not `base.yml`, an entry or history: a second copy or cache (decision/one-copy-of-the-base)."""
    base = root.parent
    # A base that is the repository itself shares its top level with the project, so only `entries/` is the base's own.
    top = () if base.resolve() == repository.resolve() else tuple(base.iterdir())
    found = [path for path in top if path.name not in {"base.yml", root.name} and path.suffix != ".md"]
    for path in root.rglob("*"):
        inspected = inspect_path(path, follow_symlinks=False)
        if path.suffix != ".yml" and inspected is not None and not stat.S_ISDIR(inspected.st_mode):
            found.append(path)
    return tuple(sorted(path.relative_to(base).as_posix() for path in found))


def mcp_problem(repository: Path) -> str:
    """Why `.mcp.json` does not start ogy the pinned way, or empty (decision/project-opens-ready)."""
    path = repository / ".mcp.json"
    if inspect_path(path) is None:
        return "there is no .mcp.json"
    try:
        entry = json.loads(path.read_text(encoding="utf-8"))["mcpServers"]["ogy"]
        args = entry["args"]
        pinned = entry["command"] == "uv" and args[:3] == ["run", "--frozen", "--no-sync"] and args[-2:] == ["ogy", "mcp"]
    except OSError, ValueError, KeyError, TypeError:
        return ".mcp.json has no ogy server entry"
    return "" if pinned else ".mcp.json starts ogy some other way than `uv run --frozen --no-sync ... ogy mcp`"
