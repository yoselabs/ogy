"""Mutable fixture patches use the typed effects accessor, preserving deletion null."""

from datetime import datetime
from pathlib import Path
from shutil import copy2, copytree
from tempfile import TemporaryDirectory
from unittest.mock import patch as mock_patch

import any_yaml
import pytest

from ogy.v3 import answers, history_events
from ogy.v3.bases import event_bases
from ogy.v3.fingerprints import fingerprint
from ogy.v3.history import History
from ogy.v3.model import Record, Value, literal_data
from ogy.v3.records import record_data, thaw_value
from ogy.v3.review_cards import review_cards
from ogy.v3.review_display import build_receipt
from ogy.v3.snapshot import Snapshot, base_path, load

LAYOUTS = pytest.mark.parametrize("layout", ["entries", "facts"])


def files(root: Path) -> dict[str, bytes]:
    return {str(path.relative_to(root)): path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}


def fixture_event(data, identity):
    """Only identity and clock are fixed; production owns completed-event sealing."""
    with mock_patch.object(history_events, "uuid4") as generated, mock_patch.object(history_events, "datetime", wraps=datetime) as clock:
        generated.return_value.hex = identity
        clock.now.return_value = datetime.fromisoformat("2026-12-14T12:00:00+00:00")
        key, event = history_events.new_event(data)
    assert key == identity
    return event


def record_answer(snapshot, address, chose, *, identity="reviewed", pending=False, synthetic=False):
    """Ordinary effective fixtures use the live builder; pending and synthetic history are explicit."""
    if pending or synthetic:
        return synthetic_answer(snapshot, address, chose, identity=identity, pending=pending)
    receipt = build_receipt(review_cards(snapshot, [address]))
    data, content = answers.answer_data(
        snapshot,
        Record({"decision": address, "option": chose}),
        receipt,
        said="Use the selected option.",
        where="unknown",
        by="owner",
        delegated=None,
    )
    event = fixture_event(data, identity)
    retained = dict(snapshot.history.content)
    for key, value in content.items():
        assert isinstance(value, dict)
        retained[key] = Record(value, readonly=True)
    snapshot.history = History({**snapshot.history.events, identity: event}, retained)
    snapshot.effective_view = None
    return event


def synthetic_answer(snapshot, address, chose, *, identity, pending):
    """Construct pending, superseded or deliberately incomplete accounts outside slice 23's live contract."""
    decision = snapshot.entries[address]
    ref = fingerprint(record_data(decision))
    before: dict[str, Value] = {address: ref}
    after = dict(before)
    retained = {**snapshot.history.content, ref: Record(record_data(decision), readonly=True)}
    selected = next(option for option in decision.options() if option.text("id") == chose)
    effects = thaw_value(selected.sets())
    for target, patch in effects.items() if isinstance(effects, dict) else ():
        live = snapshot.entries.get(target)
        before[target] = fingerprint(record_data(live)) if live else None
        if live:
            retained[fingerprint(record_data(live))] = Record(record_data(live), readonly=True)
        if pending:
            after[target] = before[target]
            continue
        if patch is None:
            after[target] = None
        elif isinstance(patch, dict):
            kind, _, entry_id = target.partition("/")
            result = (live or Record({"kind": kind, "id": entry_id})).patched(Record(patch))
            result_ref = fingerprint(record_data(result))
            after[target] = result_ref
            retained[result_ref] = Record(record_data(result), readonly=True)
    event = fixture_event(
        event_bases(
            snapshot,
            {
                "operation": "answer",
                "where": "unknown",
                "by": "owner",
                "before": before,
                "after": after,
                "supersedes": [
                    {"event": key, "target": target, "fields": [["says"]]}
                    for key, previous in snapshot.history.events.items()
                    if key != identity
                    for target in before.keys() & previous.child("after").data.keys()
                ],
                "choice": {"decision": address, "option": chose},
                "said": "Use the selected option.",
                "condition": "pending" if pending else "effective",
                "receipt": build_receipt(review_cards(snapshot, [address])),
            },
            initializes=frozenset(effects) if not pending and isinstance(effects, dict) else frozenset(),
        ),
        identity,
    )
    snapshot.history = History({**snapshot.history.events, identity: event}, retained)
    snapshot.effective_view = None
    return event


def write_answer(root, address, chose, *, identity="reviewed", pending=False, synthetic=False):
    snapshot = load(root)
    event = record_answer(snapshot, address, chose, identity=identity, pending=pending, synthetic=synthetic)
    any_yaml.replace(root / "history/events" / f"{identity}.yml", literal_data(record_data(event)))
    used = {
        ref
        for item in snapshot.history.events.values()
        for side in ("before", "after")
        for ref in item.child(side).data.values()
        if isinstance(ref, str)
    }
    for path in (root / "history/content").glob("*.yml"):
        if path.stem not in used:
            path.unlink()
    for ref, record in snapshot.history.content.items():
        if ref in used:
            any_yaml.replace(root / "history/content" / f"{ref}.yml", literal_data(record_data(record)))


def edit_options(entry: Record) -> list[Record]:
    """Build replacement fixture options before applying deliberate invalid test data."""
    data = record_data(entry).get("options", [])
    assert isinstance(data, list)
    entry.write("options", data)
    return [Record(item) for item in data if isinstance(item, dict)]


def patch_record(option: Record) -> Record:
    effects = thaw_value(option.sets())
    assert isinstance(effects, dict)
    option.write("sets", effects)
    return Record(effects)


def load_fixture(root: Path) -> Snapshot:
    """Read a private fixture copy so parallel readers do not contend on shared golden data."""
    with TemporaryDirectory(prefix="ogy-v3-fixture-") as temporary:
        target = Path(temporary) / root.name
        copytree(root, target)
        if root.name == "entries":
            copy2(base_path(root), base_path(target))
        return load(target)
