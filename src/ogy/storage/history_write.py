"""Prepare durable files as part of the existing candidate publication."""

from __future__ import annotations

from typing import TYPE_CHECKING
lazy from pathlib import Path

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Record, Value, literal_data, record_data, same_literal
from ogy.events.history import History, validate_history
from ogy.events.history_events import references
from ogy.events.history_moves import rewritten_content
from ogy.storage.path_inspection import inspect_path
lazy from ogy.storage.snapshot import Snapshot

if TYPE_CHECKING:
    from collections.abc import Mapping


def cited_by(events: Mapping[str, Record]) -> set[tuple[str, str]]:
    return {
        (address, ref)
        for event in events.values()
        for side in ("before", "after")
        for address, ref in references(event.value(side)).items()
        if isinstance(ref, str)
    }


def new_images(source: Snapshot, candidate: Snapshot, history: History) -> dict[str, Record]:
    """Every version a new event cites, kept even while it is live: another branch may change the live file, and merging the two
    lines needs each side's versions (history_merge)."""
    images: dict[str, Record] = {}
    fresh = {key: event for key, event in history.stored_events.items() if key not in source.history.stored_events}
    for address, ref in sorted(cited_by(fresh)):
        live = [entries[address] for entries in (candidate.entries, source.entries) if address in entries]
        match = next((record_data(entry) for entry in live if fingerprint(record_data(entry)) == ref), None)
        images[ref] = Record(history.resolve(address, ref, source.entries) if match is None else match, readonly=True)
    return images


def resolve_history(source: Snapshot, candidate: Snapshot, history: History) -> History:
    """Resolve references and retain content against candidate entries and the locked base."""
    images = new_images(source, candidate, history)
    retained = {**history.stored_content, **images}
    live = {fingerprint(record_data(entry)) for entry in candidate.entries.values()}
    for address, ref in sorted(cited_by(history.stored_events)):
        if ref not in live and ref not in retained:
            # Reuse validated references or the locked entry; never invent missing content.
            retained[ref] = Record(history.resolve(address, ref, source.entries), readonly=True)
    result = History(history.stored_events, retained)
    validate_history(result, candidate.entries)
    # Imported content already live that no new event cites needs no file. Existing immutable files stay.
    kept = set(rewritten_content(history.stored_events).values())  # the forms a withdrawal rewrote to stay, live or not
    return History(
        history.stored_events,
        {
            key: entry
            for key, entry in retained.items()
            if key not in live or key in images or key in source.history.stored_content or key in kept
        },
    )


def history_documents(root: Path, history: History) -> dict[Path, Value]:
    documents: dict[Path, Value] = {}
    for group, records in (("events", history.stored_events), ("content", history.stored_content)):
        for key, record in records.items():
            path = root / "history" / group / f"{key}.yml"
            if inspect_path(path) is None:
                documents[path] = literal_data(record_data(record))
    return documents


def retained_history(source: History, current: History) -> bool:
    return all(
        key in after and same_literal(record_data(value), record_data(after[key]))
        for before, after in ((source.stored_events, current.stored_events), (source.stored_content, current.stored_content))
        for key, value in before.items()
    )
