from __future__ import annotations

from typing import TYPE_CHECKING, cast

from ogy.storage.base_reading import parse_value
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
    def __init__(self) -> None:
        self._parts: list[str] = []

    def write(self, text: str) -> None:
        self._parts.append(text)

    def text(self) -> str:
        return "".join(self._parts)


def print_findings(findings: Iterable[Finding], out: Out, *, corrupt: bool = False) -> None:
    for finding in findings:
        out.write(finding.line() + finding.details() + "\n")
    if corrupt:
        out.write(CORRUPT_BASE)


def plain_value(text: str) -> Value:
    return cast("Value", parse_value(text))


def read_batch(snapshot: Snapshot, path: Path) -> Value:
    if snapshot.repository is not None:
        require_contained(path, repository_root(snapshot.repository).resolve())
    return plain_value(path.read_text(encoding="utf-8"))
