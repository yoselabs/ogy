"""Settle every clash under the base's lock: at most one sealed event, written whole or not at all."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, cast

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Record, literal_data, record_data, same_literal
from ogy.entries.values import is_missing
from ogy.events.history import extend_history, validate_history
from ogy.events.history_events import new_event, require
from ogy.events.history_resolve import Pick, read_clash, settle
from ogy.events.speaker import person_name
from ogy.review.base_projection import require_current_bases
from ogy.storage.git_reader import configured_user_name
from ogy.storage.history_write import cited_by, history_documents
from ogy.storage.path_inspection import inspect_path
from ogy.storage.publication_journal import ReloadRefusedError
from ogy.storage.snapshot import Snapshot, entry_path, load_locked, working_copy_root
from ogy.storage.storage_lock import BusyError, acquire
from ogy.storage.unmerged import unmerged_in
from ogy.write.publication import publish, require_opens
from ogy.write.staging import git_holds_a_conflict, left_in_git
from ogy.write.transactions import BatchPreview
from ogy.write.writer import refused

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from ogy.entries.model import Value
    from ogy.events.history import History
    from ogy.events.history_resolve import Clash, Settlement


# What the printed choices file leaves for the person to write; taken back unchanged, it would be recorded as their words.
SAID_HOLE = "<the owner's words>"
WHERE_HOLE = "<session>"
MEMBERS = ("choice", "option", "said")


def open_clash(snapshot: Snapshot) -> Clash:
    """What the loaded base has to settle; reads only."""
    return read_clash(snapshot.history.ledger(snapshot.entries), snapshot.entries, snapshot.forks)


def require_members(member: Value, number: int) -> dict[str, Value]:
    """One line of `choices`, or what is wrong with it."""
    shape = "each choice is {choice, option, said}"
    require(isinstance(member, dict), f"choices line {number}: {shape}; nothing was changed")
    assert isinstance(member, dict)  # noqa: S101 - required above
    missing = [name for name in MEMBERS if name not in member]
    extra = [repr(name) for name in member if name not in MEMBERS]
    wrong = [f"{', '.join(missing)} is missing"] if missing else []
    if extra:
        wrong.append(f"{', '.join(extra)} is not a field; put said in quotes when it holds a comma or a colon")
    require(not wrong, f"choices line {number}: {'; '.join(wrong)}; {shape}; nothing was changed")
    return member


def read_picks(choices: Value) -> dict[str, Pick]:
    require(isinstance(choices, list), "choices must be a list of {choice, option, said}")
    picks: dict[str, Pick] = {}
    for number, line in enumerate(choices if isinstance(choices, list) else [], 1):
        member = require_members(line, number)
        name, option, said = str(member["choice"]), member["option"], member["said"]
        require(isinstance(option, str) and bool(option), f"choice {name} names no option")
        require(isinstance(said, str) and bool(said.strip()), f"choice {name} needs the owner's words in said")
        require(
            str(said).strip() != SAID_HOLE, f"choice {name}: said still reads {SAID_HOLE}; write the owner's words; nothing was changed"
        )
        require(name not in picks, f"choice {name} is given twice")
        picks[name] = Pick(str(option), str(said))
    return picks


def require_owner(request: Value) -> tuple[str, str, dict[str, Pick]]:
    """The fingerprint, the session and the picks of a choices file."""
    require(isinstance(request, dict) and set(request) <= {"seen", "by", "where", "choices"}, "a choices file has seen, by, where, choices")
    assert isinstance(request, dict)  # noqa: S101 - required above
    require(request.get("by") == "owner", "a resolve records the owner's choices: the file needs by: owner")
    seen, where = request.get("seen"), request.get("where", "unknown")
    require(isinstance(seen, str) and bool(seen), "the choices file needs seen: the fingerprint ogy resolve printed")
    require(isinstance(where, str) and bool(where.strip()), "where must be session text or explicit unknown")
    require(
        str(where).strip() != WHERE_HOLE, f"where still reads {WHERE_HOLE}: name the session, or leave the line out; nothing was changed"
    )
    return str(seen), str(where), read_picks(request.get("choices"))


def outcome(current: Snapshot, settlement: Settlement) -> tuple[dict[str, Record], History]:
    """The entries and history as they would be once `settlement` is written; nothing is written here."""
    kept = {name: value for name, value in settlement.results.items() if not is_missing(value)}
    gone = settlement.results.keys() - kept.keys()
    entries = {
        **{name: entry for name, entry in current.entries.items() if name not in gone},
        **{name: Record(cast("dict[str, Value]", value), readonly=True) for name, value in kept.items()},
    }
    history = current.history
    if settlement.data is not None:
        identity, event = new_event(settlement.data)
        # A cited version that only the live file holds (a merged one) is filed before the file is written over.
        cited = {ref for _, ref in cited_by({**history.events, identity: event})}
        written = settlement.results
        held = [value for value in written.values() if not is_missing(value)]
        versions = [*held, *(record_data(current.entries[name]) for name in written if name in current.entries)]
        content: dict[str, Value] = {fingerprint(value): value for value in versions if fingerprint(value) in cited}
        history = extend_history(history, {identity: record_data(event)}, content)
    return entries, history


def preview(current: Snapshot, settlement: Settlement) -> Snapshot:
    """The base a settlement would leave, for saying what a choice does before it is made."""
    entries, history = outcome(current, settlement)
    return replace(current, entries=entries, history=history, forks={}, answers=None, parsed=None)


def save(root: Path, current: Snapshot, settlement: Settlement, *, repository: Path | None) -> tuple[BatchPreview, str]:
    targets = set(settlement.results)
    kept = {name: value for name, value in settlement.results.items() if not is_missing(value)}
    gone = targets - kept.keys()
    entries, history = outcome(current, settlement)
    forks: dict[str, tuple[str, ...]] = {}
    validate_history(history, entries, forks=forks)
    require(not forks, f"cannot resolve: {', '.join(sorted(forks))} would still be forked after these choices; nothing was changed")
    changes = history_documents(root, history)
    left_unmerged = unmerged_in(root)  # also an entry one side removed: its file reads as it is and Git still waits for it
    changes |= {
        entry_path(root, name): literal_data(value)
        for name, value in kept.items()
        if name in current.unmerged
        or entry_path(root, name) in left_unmerged
        or name not in current.entries
        or not same_literal(value, record_data(current.entries[name]))
    }

    def verify() -> Snapshot:
        reloaded = load_locked(root, repository=repository, recover=False)
        if reloaded.errors or targets & reloaded.forks.keys():
            message = "the written resolve does not settle the fork: " + "; ".join(error.text for error in reloaded.errors)
            raise ReloadRefusedError(message)
        require_current_bases(reloaded, targets)
        return reloaded

    # An entry Git left unmerged by a removal has a file and no reading: choosing it removed takes the file.
    removed = {path for name in gone if inspect_path(path := entry_path(root, name)) is not None}
    require_opens(root, changes, removed, repository=repository)
    held = git_holds_a_conflict(root)
    written = publish(root, changes, removed, verify, unmerged=left_unmerged)
    return BatchPreview(written, (), preview_only=False), left_in_git(root) if held else ""


def resolve_clash(
    root: Path, request: Value, *, name: str | None = None, repository: Path | None = None
) -> tuple[BatchPreview, Mapping[str, Value], str]:
    """Record the owner's choices, write the settled entries and stage what was written; a stale, partial or unsettleable request
    changes nothing. The text says what is left to do in Git."""
    try:
        seen, where, picks = require_owner(request)
        root = working_copy_root(root, repository)
        with acquire(root, "ogy v3 resolve"):
            current = load_locked(root, repository=repository, bootstrap=True)
            if current.errors:
                return refused(current, "; ".join(error.text for error in current.errors)), {}, ""
            clash = open_clash(current)
            require(seen == clash.fingerprint, "stale seen: the clash changed or was not shown; run ogy resolve and read it again")
            require(bool(clash.targets), "nothing to resolve")
            settlement = settle(clash, current.entries, picks, where=where)
            if settlement.data is not None:  # who made it, as an answer records it; inside before new_event, so the seal covers it
                person = person_name("owner", name, lambda: configured_user_name(root))
                settlement.data["name"] = person
            result, left = save(root, current, settlement, repository=repository)
            return result, settlement.results, left
    except (ValueError, BusyError) as error:
        return refused(Snapshot(), str(error)), {}, ""
