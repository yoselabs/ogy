"""A file Git left unmerged. An entry with history is read from it, as a clash the owner settles; the conflicted file is only
asked whether both sides hold nothing the history lacks. Every other file is named for the person to fix by hand.
Git is asked only when a file does not read, so an ordinary load costs nothing."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import any_yaml

from ogy.entries.model import Record, record_data, same_literal, validate_entry
from ogy.events.history_events import require
from ogy.events.history_merge import touching
from ogy.events.history_resolve import heads, unrecorded
from ogy.events.history_writes import in_chain
from ogy.storage.git_reader import GitError, containing_repository, continuing_command, stage_written, unmerged_paths
from ogy.storage.path_inspection import base_path, entry_path

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence
    from pathlib import Path

    from ogy.entries.model import Value
    from ogy.events.history import History

BY_HAND = "settle that file by hand, then git add it, or git rm it"


def unmerged_in(root: Path) -> frozenset[Path]:
    """The unmerged files of the repository holding the base; none when Git cannot say, and the reading error then stands."""
    try:
        repository = containing_repository(root)
        return frozenset() if repository is None else unmerged_paths(repository)
    except OSError, ValueError, GitError:
        return frozenset()


def left_unmerged(root: Path) -> list[str]:
    """One line per unmerged file of a base that could not be read at all."""
    base = base_path(root)
    ours = (path for path in unmerged_in(root) if path == base or path.is_relative_to(root))
    return [f"Git left {path} unmerged: {BY_HAND}" for path in sorted(ours)]


def conflict_sides(content: bytes) -> tuple[bytes, bytes] | None:
    """The two files Git's conflict markers hold (a diff3 base section belongs to neither); None without a whole set of markers."""
    sides: tuple[list[bytes], list[bytes]] = ([], [])
    state, found = "both", False
    for line in content.splitlines(keepends=True):
        if state == "both" and line.startswith(b"<<<<<<< "):
            state, found = "ours", True
        elif state == "ours" and line.startswith(b"||||||| "):
            state = "base"
        elif state in {"ours", "base"} and line.rstrip() == b"=======":
            state = "theirs"
        elif state == "theirs" and line.startswith(b">>>>>>> "):
            state = "both"
        else:
            if state in {"both", "ours"}:
                sides[0].append(line)
            if state in {"both", "theirs"}:
                sides[1].append(line)
    return (b"".join(sides[0]), b"".join(sides[1])) if found and state == "both" else None


def read_side(content: bytes) -> Record:
    return validate_entry(cast("Value", any_yaml.load_plain(content.decode("utf-8"))))


def from_history(root: Path, path: Path, content: bytes, history: History, entries: Mapping[str, Record]) -> tuple[Record, tuple[str, ...]]:
    """The recorded version that stands in for a conflicted entry file, and the events the settlement follows. Refused when the
    history cannot give it, or a side of the file holds something no recorded version does."""
    address = path.relative_to(root).with_suffix("").as_posix()
    ledger = history.ledger(entries)
    keys = touching(ledger, address)
    require(any(in_chain(ledger.events[key], address) for key in keys), "it has no history")
    sides = conflict_sides(content)
    require(sides is not None, "it is not a whole conflict and not an entry")
    assert sides is not None  # noqa: S101 - required above
    recorded = [
        ledger.version(key, address, side)
        for key in sorted(keys)
        for side in ("before", "after")
        if isinstance(ledger.events[key].child(side).value(address), str)
    ]
    ours, theirs = (read_side(side) for side in sides)
    lost = sorted({field for side in (ours, theirs) for field in unrecorded(side, recorded)})
    require(not lost, f"a side holds what its history does not record ({', '.join(lost)})")
    tips = tuple(heads(ledger, address))
    ends = [ledger.version(key, address, "after") for key in tips if isinstance(ledger.events[key].child("after").value(address), str)]
    require(bool(ends), "its history ends without it")
    # The side Git calls ours, when it is one of the ends; either gives the same settlement.
    chosen = next((end for end in ends if same_literal(end, record_data(ours))), ends[0])
    entry = Record(cast("dict[str, Value]", chosen), readonly=True)
    require(path == entry_path(root, entry.address), "its history names another file")
    return entry, tips


def stage(root: Path, repository: Path | None, written: Sequence[Path]) -> str:
    """Stage what was written and say what is left to the person; empty outside a repository."""
    try:
        repository = repository or containing_repository(root)
        if repository is None:
            return ""
        try:
            stage_written(repository, written)
        except GitError as error:
            return f"written but not staged ({error}); git add it, then {continuing_command(repository)}"
        command = continuing_command(repository)
        left = sorted(str(path.relative_to(repository)) for path in unmerged_paths(repository))
    except (OSError, ValueError, GitError) as error:
        return f"written; Git could not be asked what is left ({error})"
    if left:
        return f"staged what was written; next: fix by hand and git add {', '.join(left)}; then {command}"
    return f"staged what was written; next: {command}"
