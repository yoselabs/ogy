"""Prepare durable files as part of the existing candidate publication."""

from __future__ import annotations

lazy from pathlib import Path

from ogy.v3.fingerprints import fingerprint
from ogy.v3.history import History, extend_history, validate_history
from ogy.v3.history_events import references
from ogy.v3.model import Record, Value, literal_data, record_data, same_literal
from ogy.v3.path_inspection import inspect_path
lazy from ogy.v3.snapshot import Snapshot


def prepare_history(source: Snapshot, candidate: Snapshot, events: dict[str, Value], content: dict[str, Value]) -> History:
    return resolve_history(source, candidate, extend_history(source.history, events, content))


def resolve_history(source: Snapshot, candidate: Snapshot, history: History) -> History:
    """Resolve batch-supplied references and validate the complete account before projection."""
    retained = dict(history.content)
    live = {fingerprint(record_data(entry)) for entry in candidate.entries.values()}
    for event in history.events.values():
        for side in ("before", "after"):
            for address, ref in references(event.value(side)).items():
                if isinstance(ref, str) and ref not in live and ref not in retained:
                    # Reuse the reader's baseline; missing imported content is never invented.
                    saved = source.history.resolve(address, ref, source.entries)
                    retained[ref] = Record(saved, readonly=True)
    result = History(history.events, retained)
    validate_history(result, candidate.entries)
    # Imported content already live needs no second file. Existing immutable files stay.
    return History(history.events, {key: entry for key, entry in retained.items() if key not in live or key in source.history.content})


def history_documents(root: Path, history: History) -> dict[Path, Value]:
    documents: dict[Path, Value] = {}
    for group, records in (("events", history.events), ("content", history.content)):
        for key, record in records.items():
            path = root / "history" / group / f"{key}.yml"
            if inspect_path(path) is None:
                documents[path] = literal_data(record_data(record))
    return documents


def retained_history(source: History, current: History) -> bool:
    return all(
        key in after and same_literal(record_data(value), record_data(after[key]))
        for before, after in ((source.events, current.events), (source.content, current.content))
        for key, value in before.items()
    )
