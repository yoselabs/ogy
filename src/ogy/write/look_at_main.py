"""Before a write, what the remote's main holds that this copy lacks (decision/look-before-answer-save, duplicate-check-reach)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

import any_yaml

from ogy.check.similar import similar_decisions
from ogy.entries.model import Record, Value, validate_entry
from ogy.events.history_events import read_event
from ogy.events.history_moves import move_aliases
from ogy.events.set_aside import set_aside
from ogy.storage.git_reader import GitError, NoLookError, RemoteMain, committed_files, remote_main
from ogy.storage.snapshot import Snapshot

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path


@dataclass(frozen=True)
class Look:
    """What to tell the caller; `refused` when main holds an answer that must be merged first."""

    text: str = ""
    refused: bool = False


def missed(reason: object) -> str:
    return f"could not look at main: {reason}; only this copy was checked\n"


def read_main(snapshot: Snapshot, folder: str, wanted: Callable[[str], bool]) -> tuple[RemoteMain, dict[Path, Value]]:
    """The base's files under `folder` on the remote's main that `wanted` picks by stem, read and parsed."""
    root = snapshot.storage_root
    if root is None:
        message = "the base has no directory"
        raise NoLookError(message)
    try:
        root = root.resolve()
        main = remote_main(root)
        files: dict[Path, bytes] = {} if main.merged else committed_files(main.reader, root, folder, wanted)
        return main, {path: cast("Value", any_yaml.load_plain(content.decode("utf-8"))) for path, content in files.items()}
    except (GitError, OSError, ValueError, any_yaml.YAMLError) as error:
        message = "main could not be read"
        raise NoLookError(message) from error


def answered_on_main(snapshot: Snapshot, choices: Value) -> Look:
    """Answers on main, absent here, to a decision in `choices`. Events are compared by id, so only the new ones are read."""
    asked = [choice.get("decision") for choice in choices if isinstance(choice, dict)] if isinstance(choices, list) else []
    local = snapshot.history.stored_events
    try:
        main, files = read_main(snapshot, "history/events", lambda identity: identity not in local)
        missing = {path.stem: read_event(path.stem, value) for path, value in files.items()}
    except (NoLookError, ValueError) as error:
        return Look(missed(error))
    events = {**local, **missing}
    aliases, discarded = move_aliases(events), set_aside(events)
    wanted = {aliases.get(address, address) for address in asked if isinstance(address, str)}
    held = sorted(
        (
            event
            for identity, event in missing.items()
            if event.text("operation") == "answer"
            and identity not in discarded
            and aliases.get(address := event.child("choice").text("decision"), address) in wanted
        ),
        key=lambda event: event.text("at"),
    )
    if not held:
        return Look()
    fetch = f"git fetch {main.remote} && git merge {main.remote}/{main.branch}"
    tail = f"nothing saved; fetch and merge {main.branch} first ({fetch}), then review the card again\n"
    return Look("".join(answer_line(main, event) for event in held) + tail, refused=True)


def answer_line(main: RemoteMain, event: Record) -> str:
    choice = event.child("choice")
    pending = ", pending" if event.text("condition") == "pending" else ""
    said = " ".join(event.text("said").split())
    return (
        f"{main.branch} already answered {choice.text('decision')}: option {choice.text('option')}{pending}, "
        f"by {event.text('by')} at {event.text('at')}, in {event.text('where')}: {said}\n"
    )


def similar_on_main(before: Snapshot, after: Snapshot) -> str:
    """For each decision the batch creates, those only main has that ask or set alike, by the rule used for local ones."""
    created = sorted(address for address in set(after.entries) - set(before.entries) if after.entries[address].text("kind") == "decision")
    if not created:
        return ""
    try:
        main, files = read_main(before, "decision", lambda identity: f"decision/{identity}" not in before.entries)
        theirs = Snapshot(entries={f"decision/{path.stem}": validate_entry(value) for path, value in files.items()})
    except (NoLookError, ValueError) as error:
        return missed(error)
    lines: list[str] = []
    for address in created:
        # No address to skip: main's card under the very same id is judged like any other.
        found = similar_decisions(theirs, after.entries[address], "")
        lines += [f"similar to {address}: {other} on {main.branch} ({why}); say whether it is the same question\n" for other, why in found]
    return "".join(lines)
