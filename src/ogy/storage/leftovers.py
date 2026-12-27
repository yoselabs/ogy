"""History files a cancelled merge left behind: untracked, and naming events or versions the merge took with it. They are only
named; the person deletes them."""

from __future__ import annotations

from copy import deepcopy
from typing import TYPE_CHECKING

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import record_data
from ogy.events.history import decode_history, validate_history
from ogy.storage.git_reader import GitError, containing_repository, stopped_operation, untracked_paths

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from ogy.entries.model import Record
    from ogy.storage.document_store import Stored


def links(event: object) -> tuple[set[str], set[str]]:
    """The events an event follows and the versions it cites."""
    record = event if isinstance(event, dict) else {}
    follows: set[str] = set()
    for name in ("follows", "supersedes"):
        items = record.get(name)
        if isinstance(items, list):
            follows |= {str(item.get("event")) for item in items if isinstance(item, dict)}
    sides = (record.get("before"), record.get("after"))
    cited = {ref for side in sides if isinstance(side, dict) for ref in side.values() if isinstance(ref, str)}
    return follows, cited


def leftovers(root: Path, files: Mapping[Path, Stored], entries: dict[str, Record]) -> list[Path]:
    """The untracked history files without which the history reads again; none when that does not mend it."""
    try:
        repository = containing_repository(root)
        if repository is None or stopped_operation(repository) is not None:
            return []
        untracked = untracked_paths(repository) & files.keys()
        if not untracked:
            return []
        events = {path: links(document.value()) for path, document in files.items() if path.parent.name == "events"}
        versions = {path.stem for path in files if path.parent.name == "content"}
        versions |= {fingerprint(record_data(entry)) for entry in entries.values()}
        left: set[Path] = set()
        while True:
            names = {path.stem for path in events.keys() - left}
            lost = {path for path in (events.keys() & untracked) - left if not (events[path][0] <= names and events[path][1] <= versions)}
            if not lost:
                break
            left |= lost
        cited = {ref for path, (_, refs) in events.items() if path not in left for ref in refs}
        left |= {path for path in untracked if path.parent.name == "content" and path.stem not in cited}
        # A copy each: the load read these documents once already, and a record is built on the very values it is given.
        rest = {path: lambda document=document: deepcopy(document.value()) for path, document in files.items() if path not in left}
        validate_history(decode_history(rest, root), entries, forks={})
    except OSError, UnicodeError, ValueError, GitError:
        return []
    return sorted(left)
