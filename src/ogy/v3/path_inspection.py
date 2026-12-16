"""Explicit storage classification, shared by discovery and publication."""

from __future__ import annotations

from typing import TYPE_CHECKING

HISTORY_DIRECTORY = "history"
HISTORY_GROUPS = frozenset({"events", "content"})

if TYPE_CHECKING:
    from os import stat_result
    from pathlib import Path


class InspectionError(ValueError):
    """Storage metadata could not establish presence or genuine absence."""


def discovery_error(error: OSError) -> None:
    message = f"snapshot discovery failed: {error}"
    raise ValueError(message) from error


def base_path(root: Path) -> Path:
    return root.parent / "base.yml" if root.name == "entries" else root / "base.yml"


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
