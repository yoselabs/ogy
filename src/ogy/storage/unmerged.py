"""A file Git left unmerged. An entry with history is read from it, as a clash the owner settles; the conflicted file is only
asked whether both sides hold nothing the history lacks. Every other file is named for the person to fix by hand.
Git is asked only when a file does not read, so an ordinary load costs nothing."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import any_yaml

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Record, record_data, same_literal, validate_entry
from ogy.events.history_events import require
from ogy.events.history_keys import HISTORY_DIRECTORY
from ogy.events.history_merge import touching
from ogy.events.history_resolve import heads, unrecorded
from ogy.events.history_writes import in_chain
from ogy.storage.git_reader import GitError, containing_repository, one_sided, stopped_operation, takes_away, unmerged_paths
from ogy.storage.path_inspection import base_path, entry_path

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from ogy.entries.model import Value
    from ogy.events.history import History

BY_HAND = "settle that file by hand, then git add it"


def unmerged_in(root: Path) -> frozenset[Path]:
    """The unmerged files of the repository holding the base; none when Git cannot say, and the reading error then stands."""
    try:
        repository = containing_repository(root)
        return frozenset() if repository is None else unmerged_paths(repository)
    except OSError, ValueError, GitError:
        return frozenset()


def one_side(root: Path, path: Path) -> tuple[str | None, str | None]:
    """The stopped operation and what it met in this entry (`removed`, `created` or neither)."""
    try:
        repository = containing_repository(root)
        operation = None if repository is None else stopped_operation(repository)
        if repository is None or operation is None:
            return None, None
        return operation, one_sided(repository, operation, path)
    except OSError, ValueError, GitError:
        return None, None


def cannot_settle(path: Path, operation: str, met: str) -> str:
    """The line for an entry ogy cannot settle yet, with the way that does work."""
    what = {
        "removed": "one side removed this entry and the other changed it",
        "created": "both sides created this entry, each with its own content",
    }[met]
    return (
        f"Git left {path} unmerged: {what}, and ogy cannot settle that yet."
        f" `git {operation} --abort` puts the base back as it was before the {operation}"
    )


def history_line(root: Path, path: Path) -> str:
    operation = one_side(root, path)[0]
    way = BY_HAND if operation is None else f"`git {operation} --abort` puts the base back as it was before the {operation}"
    return f"Git left {path} unmerged, a history file, which is written once and never edited: {way}"


def history_taken_away(root: Path) -> str | None:
    """A stopped revert of a commit that wrote history removes events, which no settlement can bring back."""
    try:
        repository = containing_repository(root)
        if repository is None or stopped_operation(repository) != "revert":
            return None
        if not takes_away(repository, root.resolve() / HISTORY_DIRECTORY / "events"):
            return None
    except OSError, ValueError, GitError:
        return None
    return (
        "the stopped revert takes history files away, and history is never removed, so ogy cannot settle this."
        " `git revert --abort` puts the base back as it was before the revert"
    )


def unmerged_causes(root: Path) -> list[str]:
    """Why a base could not be read at all, when the reason is a file Git left unmerged. `base.yml` alone, else the history files,
    else the entries removed or created on one side: each is what to do before anything else can be read."""
    base = base_path(root)
    unmerged = unmerged_in(root)
    if base in unmerged:
        return [f"Git left {base} unmerged: settle it by hand, then git add it; ogy reads the rest of the base after that"]
    if reverted := history_taken_away(root):
        return [reverted]
    history = sorted(path for path in unmerged if path.is_relative_to(root / HISTORY_DIRECTORY))
    if history:
        return [history_line(root, path) for path in history]
    causes = []
    for path in sorted(path for path in unmerged if path.is_relative_to(root)):
        operation, met = one_side(root, path)
        if operation is not None and met is not None:
            causes.append(cannot_settle(path, operation, met))
    return causes


def unreadable_line(root: Path, path: Path, reason: Exception, history: History, entries: Mapping[str, Record]) -> str:
    """What to say of an unmerged entry that cannot be read from its history."""
    address = path.relative_to(root).with_suffix("").as_posix()
    if touching(history.ledger(entries), address) or one_side(root, path)[1] != "created":
        return f"Git left {path} unmerged and ogy cannot read it from its history, as {reason}: {BY_HAND}"
    return (
        f"Git left {path} unmerged: both sides created this entry, each with its own content, and ogy cannot settle that yet."
        f" Keep one side's file (`git checkout --ours -- {path}`, or `--theirs`), then `git add {path}`"
    )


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


def same_content(path: Path, content: bytes) -> bytes:
    """A content file is named by what it holds. Two versions of ogy write the same content in different bytes, so Git may leave
    one unmerged; when both sides hold what the name stands for there is nothing to ask, and one side is read."""
    sides = conflict_sides(content) if b"<<<<<<< " in content else None
    if sides is None:
        return content
    try:
        named = all(fingerprint(cast("Value", any_yaml.load_plain(side.decode("utf-8")))) == path.stem for side in sides)
    except UnicodeError, ValueError, any_yaml.YAMLError:
        return content
    return sides[0] if named else content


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
