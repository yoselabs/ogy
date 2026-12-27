"""What every v3 verb prints for findings and for a base it cannot trust, and how it reads a batch file (ogy-06mr5, ogy-wlxsy)."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from ogy.storage.base_documents import parse_value
from ogy.storage.git_reader import repository_root
from ogy.storage.snapshot import require_contained

if TYPE_CHECKING:
    from collections.abc import Iterable
    from pathlib import Path

    from ogy.effective.links import Finding
    from ogy.entries.values import Value
    from ogy.storage.snapshot import Snapshot

CORRUPT_BASE = "Integrity corrupt; no trustworthy base. Affected scope is named above.\n"


class Out:
    """The text a verb prints, collected: a verb answers with it, nothing is written to the process's streams."""

    def __init__(self) -> None:
        self._parts: list[str] = []

    def write(self, text: str) -> None:
        self._parts.append(text)

    def text(self) -> str:
        return "".join(self._parts)


def print_findings(findings: Iterable[Finding], out: Out, *, corrupt: bool = False) -> None:
    """Each finding on its line with its details; `corrupt` ends with the footer that says the base cannot be trusted."""
    for finding in findings:
        out.write(finding.line() + finding.details() + "\n")
    if corrupt:
        out.write(CORRUPT_BASE)


def plain_value(text: str) -> Value:
    """Plain YAML as a value; the cast widens the invariant mutable containers."""
    return cast("Value", parse_value(text))


def read_batch(snapshot: Snapshot, path: Path) -> Value:
    """A YAML batch file, held inside the repository when the snapshot has one; the caller words the errors."""
    if snapshot.repository is not None:
        require_contained(path, repository_root(snapshot.repository).resolve())
    return plain_value(path.read_text(encoding="utf-8"))
