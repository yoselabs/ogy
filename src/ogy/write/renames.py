"""An id changes only through a move: the batch member `move: {id}` renames an entry and every citation of it in one write."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from ogy.entries.fingerprints import fingerprint
from ogy.entries.identities import validate_identity
from ogy.entries.model import KINDS, Record, Value, literal_data, record_data, same_literal, shape_error, text_matches, validate_entry
from ogy.events.history import History
from ogy.events.history_events import new_event, read_event
from ogy.events.history_moves import follow_mapping, moved_address
from ogy.storage.history_write import resolve_history

if TYPE_CHECKING:
    from ogy.storage.snapshot import Snapshot


def rename_requests(batch: Value) -> dict[str, str] | None:
    """Old address -> new address for a batch of id moves; None when the batch asks for none. An id move stands alone in its batch."""
    if not isinstance(batch, list) or not any(
        isinstance(item, dict) and isinstance(item.get("move"), dict) and "id" in item["move"] for item in batch
    ):
        return None
    renames: dict[str, str] = {}
    for member in batch:
        move = member.get("move") if isinstance(member, dict) else None
        address = member.get("address") if isinstance(member, dict) else None
        if not (isinstance(member, dict) and set(member) == {"address", "move"} and isinstance(move, dict) and set(move) == {"id"}):
            shape_error("an id move stands alone: every member of its batch is a move of an id", "move")
        kind, _, identity = str(address).partition("/")
        new = move["id"]
        if kind not in KINDS or not text_matches(identity, "id") or not isinstance(new, str) or not text_matches(new, "id"):
            shape_error("a move of an id names kind/id and a new id", "move")
        if kind == "area":
            shape_error("an area is cited by its bare id everywhere; renaming one is not supported", "move")
        if str(address) in renames:
            shape_error(f"duplicate batch address {address}", "address")
        renames[str(address)] = f"{kind}/{new}"
    return renames


def moved_entries(snapshot: Snapshot, renames: dict[str, str]) -> dict[str, Record]:
    """Every entry under its new address with each citation of a moved address renamed; untouched entries stay the same objects."""
    chosen: list[str] = []
    for old, new in renames.items():
        if old not in snapshot.entries:
            shape_error(f"move target does not exist: {old}", "address")
        identity = new.partition("/")[2]
        validate_identity(identity, (*(entry.text("id") for entry in snapshot.entries.values()), *chosen), snapshot.reserved_ids)
        chosen.append(identity)
    entries: dict[str, Record] = {}
    for address, entry in snapshot.entries.items():
        data = record_data(entry)
        moved = follow_mapping(data, renames)
        target = moved_address(address, renames)
        entries[target] = entry if same_literal(moved, data) else validate_entry(moved, target)
    return entries


def move_events(snapshot: Snapshot, renames: dict[str, str], entries: dict[str, Record]) -> dict[str, Record]:
    """One move event per rename, joined to the entry's earlier events so its answers and bases carry on."""
    drafts = {}
    rewritten: dict[str, Value] = {
        fingerprint(record_data(entry)): fingerprint(record_data(entries[moved_address(address, renames)]))
        for address, entry in snapshot.entries.items()
        if entries[moved_address(address, renames)] is not entry
    }
    for old, new in renames.items():
        ref = fingerprint(record_data(entries[new]))
        key, event = new_event(
            {
                "operation": "move",
                "where": "unknown",
                "by": "agent",
                "from": old,
                "before": {new: ref},
                "after": {new: ref},
                "content": rewritten,
            }
        )
        drafts[key] = event
    drafted = History({**snapshot.history.stored_events, **drafts}, snapshot.history.stored_content)
    seen = drafted.events
    events = {}
    for key, event in drafts.items():
        new = next(iter(event.child("before").data))
        previous = drafted.head(new, entries)
        unbased: list[Value] = [
            {"event": other, "target": new}
            for other, item in seen.items()
            if other != key and new in item.child("before").data and new not in item.child("base").data
        ]
        base = previous[1] if previous else literal_data(record_data(entries[new]))
        follows: list[Value] = [{"event": parent, "target": new} for parent in previous[0]] if previous else unbased
        data = record_data(event)
        data["base"] = {new: base}
        if follows:
            data["follows"] = follows
        events[key] = read_event(key, data)
    return events


def renamed_snapshot(snapshot: Snapshot, renames: dict[str, str]) -> Snapshot:
    """The base after the renames: entries moved and rewritten, move events recorded, old ids reserved; nothing else changes."""
    entries = moved_entries(snapshot, renames)
    history = History({**snapshot.history.stored_events, **move_events(snapshot, renames, entries)}, snapshot.history.stored_content)
    candidate = replace(
        snapshot,
        entries=entries,
        subjects={},
        history=history,
        reserved_ids=snapshot.reserved_ids | {address.partition("/")[2] for address in renames},
        selection_origins={},
        answers=None,
    )
    stored = resolve_history(snapshot, candidate, replace(history, baseline=snapshot.history.baseline))
    return replace(candidate, history=stored.reviewed(candidate.entries))
