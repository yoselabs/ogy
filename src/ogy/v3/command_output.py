"""What every v3 verb prints for findings and for a base it cannot trust, and how it reads a batch file (ogy-06mr5, ogy-wlxsy)."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, cast

import any_yaml

from ogy.v3.git_reader import repository_root
from ogy.v3.snapshot import require_contained

if TYPE_CHECKING:
    from collections.abc import Iterable
    from pathlib import Path

    from ogy.v3.links import Finding
    from ogy.v3.snapshot import Snapshot
    from ogy.v3.values import Value

CORRUPT_BASE = "Integrity corrupt; no trustworthy base. Affected scope is named above.\n"


def print_findings(findings: Iterable[Finding], *, corrupt: bool = False) -> None:
    """Each finding on its line with its details; `corrupt` ends with the footer that says the base cannot be trusted."""
    for finding in findings:
        sys.stdout.write(finding.line() + finding.details() + "\n")
    if corrupt:
        sys.stdout.write(CORRUPT_BASE)


def plain_value(text: str) -> Value:
    """Plain YAML as a value; the cast widens the invariant mutable containers."""
    return cast("Value", any_yaml.load_plain(text))


def read_batch(snapshot: Snapshot, path: Path) -> Value:
    """A YAML batch file, held inside the repository when the snapshot has one; the caller words the errors."""
    if snapshot.repository is not None:
        require_contained(path, repository_root(snapshot.repository).resolve())
    return plain_value(path.read_text(encoding="utf-8"))
