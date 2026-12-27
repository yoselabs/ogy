"""Before a write, what the remote's main holds that this copy lacks (decision/look-before-answer-save, duplicate-check-reach)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

from ogy.check.similar import similar_decisions
from ogy.effective.postponement import postponed_words, until_instant
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Record, Value, record_data, validate_entry
from ogy.events.history_events import read_event
from ogy.events.same_answer import bound_option, given_twice
from ogy.events.set_aside import set_aside
from ogy.events.speaker import made_by, made_on
from ogy.storage.base_reading import documents
from ogy.storage.git_reader import GitError, NoLookError, RemoteMain, committed_files, remote_main
from ogy.storage.snapshot import Snapshot

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from pathlib import Path


@dataclass(frozen=True)
class Look:
    """What to tell the caller; `refused` when main holds an answer that must be merged first."""

    text: str = ""
    refused: bool = False


def missed(reason: object) -> str:
    return f"could not look at main: {reason}; only this copy was checked\n"


def looked(main: RemoteMain) -> str:
    return f"looked at {main.remote}/{main.branch}; other remotes were not checked\n" if main.others else ""


def read_main[T](
    snapshot: Snapshot, folder: str, wanted: Callable[[str], bool], decode: Callable[[str, Value], T]
) -> tuple[RemoteMain, dict[str, T]]:
    """The base's files under `folder` on the remote's main that `wanted` picks by stem, each decoded, by stem."""
    root = snapshot.storage_root
    if root is None:
        message = "the base has no directory"
        raise NoLookError(message)
    try:
        root = root.resolve()
        main = remote_main(root)
        relative = root.relative_to(main.reader.root)
        under = "" if relative == relative.parent else f"{relative.as_posix()}/"
        if not any(path.startswith(under) for path in main.reader.tree().files):
            message = f"{main.branch} has no folder {relative.as_posix()}"
            raise NoLookError(message)
        files: dict[Path, bytes] = {} if main.merged else committed_files(main.reader, root, folder, wanted)
    except (GitError, OSError, ValueError) as error:
        message = "main could not be read"
        raise NoLookError(message) from error
    result: dict[str, T] = {}
    named = {path.relative_to(root.parent).as_posix(): path for path in files}
    for name, document in documents({name: files[path] for name, path in named.items()}, root.parent).items():
        path = named[name]
        try:
            result[path.stem] = decode(path.stem, cast("Value", document.value()))
        except ValueError as error:
            message = f"damaged file on {main.branch}: {path.relative_to(main.reader.root).as_posix()}"
            raise NoLookError(message) from error
    return main, result


def first_addresses(events: Mapping[str, Record]) -> Callable[[str], str]:
    """The address an entry was created under, whatever it was renamed to: two branches that rename it differently agree on it."""
    moves = (event for event in events.values() if event.text("operation") == "move")
    came_from = {next(iter(event.child("before").data)): event.text("from") for event in moves}

    def first(address: str) -> str:
        seen = set()
        while address in came_from and address not in seen:
            seen.add(address)
            address = came_from[address]
        return address

    return first


def answered_on_main(snapshot: Snapshot, choices: Value) -> Look:
    """Answers on main, absent here, to a decision in `choices`. Events are compared by id, so only the new ones are read."""
    asked = [choice.get("decision") for choice in choices if isinstance(choice, dict)] if isinstance(choices, list) else []
    local = snapshot.history.stored_events
    theirs: set[str] = set()

    def lacking(identity: str) -> bool:
        theirs.add(identity)
        return identity not in local

    try:
        main, missing = read_main(snapshot, "history/events", lacking, read_event)
    except NoLookError as error:
        return Look(missed(error))
    events = {**local, **missing}
    first, discarded = first_addresses(events), set_aside(events)
    wanted = {first(address) for address in asked if isinstance(address, str)}
    held = sorted(
        (
            event
            for identity, event in missing.items()
            if event.text("operation") == "answer" and identity not in discarded and first(event.child("choice").text("decision")) in wanted
        ),
        key=lambda event: event.text("at"),
    )
    if not held:
        return Look(looked(main))
    fetch = f"git fetch {main.remote} && git merge {main.remote}/{main.branch}"
    if main.shallow:
        fetch = f"git fetch --unshallow {main.remote} && {fetch}"
    told = "".join(answer_line(main, event) for event in held)
    ours = [event for identity, event in local.items() if identity not in theirs and event.text("operation") == "answer"]
    if same_as_given(snapshot, held, ours, choices):
        merging = f"the same answer as yours: it counts once after you merge {main.branch} ({fetch})\n"
        return Look(looked(main) + told + merging)
    tail = f"nothing saved; fetch and merge {main.branch} first ({fetch}), then review the card again\n"
    return Look(looked(main) + told + tail, refused=True)


def same_as_given(snapshot: Snapshot, held: list[Record], ours: list[Record], choices: Value) -> bool:
    """Whether every answer main holds is the one being given, so that the two count once after the merge. `ours` are this
    copy's answers main lacks: with one of them to the same card, this side has answered more than once."""
    asked = [Record(choice) for choice in choices if isinstance(choice, dict)] if isinstance(choices, list) else []
    given = {choice.text("decision"): choice for choice in asked}

    def on(events: list[Record], decision: str) -> list[Record]:
        return [event for event in events if event.child("choice").text("decision") == decision]

    try:
        return all(
            decision in given and same_as(snapshot, on(held, decision), on(ours, decision), given[decision])
            for decision in {event.child("choice").text("decision") for event in held}
        )
    except NoLookError, ValueError:  # what cannot be compared is merged and read first
        return False


def same_as(snapshot: Snapshot, held: list[Record], ours: list[Record], choice: Record) -> bool:
    """`given_twice` of main's side and this one, `choice` answered on this copy as it stands."""
    live = {address: record_data(entry) for address, entry in snapshot.entries.items()}
    named = {fingerprint(entry): entry for entry in live.values()}

    def read(address: str, ref: str) -> dict[str, Value] | None:
        saved = snapshot.history.retained(address, ref)
        if saved is not None:
            return record_data(saved)
        if ref in named:
            return named[ref]
        _, found = read_main(snapshot, "history/content", lambda name: name == ref, lambda _, value: validate_entry(value))
        return record_data(found[ref]) if ref in found else None

    decision = choice.text("decision")
    pending = choice.has("until")
    mine: dict[str, Value] = {"choice": record_data(choice), "condition": "pending" if pending else "effective"}
    if pending:
        mine["until"] = until_instant(choice.value("until"))
    if decision not in live:
        return False
    option = bound_option(Record(mine), snapshot.entries[decision])
    sets = record_data(option).get("sets")
    targets = [decision, *(sets if isinstance(sets, dict) else {})]
    mine["before"] = {address: fingerprint(live[address]) if address in live else None for address in targets}
    return given_twice([*ours, Record(mine)], held, read)


def answer_line(main: RemoteMain, event: Record) -> str:
    choice = event.child("choice")
    named = f"option {choice.text('option')}" if choice.has("option") else ""
    postponed = postponed_words(event) if event.has("until") else ""
    said = " ".join(event.text("said").split())
    return (
        f"{main.branch} already answered {choice.text('decision')}: {', '.join(filter(None, (named, postponed)))} "
        f'({made_by(event, None)}, {made_on(event, None)}: "{said}", in {event.text("where")})\n'
    )


def similar_on_main(before: Snapshot, after: Snapshot) -> str:
    """For each decision the batch creates, those only main has that ask or set alike, by the rule used for local ones."""
    created = sorted(address for address in set(after.entries) - set(before.entries) if after.entries[address].text("kind") == "decision")
    if not created:
        return ""
    try:
        main, records = read_main(
            before, "decision", lambda identity: f"decision/{identity}" not in before.entries, lambda _, value: validate_entry(value)
        )
    except NoLookError as error:
        return missed(error)
    theirs = Snapshot(entries={f"decision/{identity}": record for identity, record in records.items()})
    lines = [looked(main)]
    for address in created:
        # No address to skip: main's card under the very same id is judged like any other.
        found = similar_decisions(theirs, after.entries[address], "")
        lines += [f"similar to {address}: {other} on {main.branch} ({why}); say whether it is the same question\n" for other, why in found]
        if address in theirs.entries and address not in dict(found):
            says = " ".join(theirs.entries[address].text("says").split())
            lines.append(f"{main.branch} already uses {address} for another question: {says}; choose another id\n")
    return "".join(lines)
