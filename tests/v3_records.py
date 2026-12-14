"""Mutable fixture patches use the typed effects accessor, preserving deletion null."""

from pathlib import Path
from shutil import copy2, copytree
from tempfile import TemporaryDirectory

import any_yaml

from ogy.v3.fingerprints import fingerprint
from ogy.v3.history import History
from ogy.v3.history_events import read_event
from ogy.v3.model import Record, literal_data
from ogy.v3.records import record_data, thaw_value
from ogy.v3.snapshot import Snapshot, base_path, load


def record_answer(snapshot, address, chose, *, identity="reviewed", pending=False):
    """Construct structural reviewed history at the fixture boundary, not inline assent."""
    decision = snapshot.entries[address]
    ref = fingerprint(record_data(decision))
    event = read_event(
        identity,
        {
            "operation": "answer",
            "at": "2026-12-14T12:00:00+00:00",
            "where": "unknown",
            "by": "owner",
            "before": {address: ref},
            "after": {address: ref},
            "choice": {"decision": address, "option": chose},
            "said": "Use the selected option.",
            "condition": "pending" if pending else "effective",
            "receipt": {"cards": [], "meaning": "a" * 64, "targets": {}, "effects": {}, "authority": {}},
        },
    )
    snapshot.history = History(
        {**snapshot.history.events, identity: event}, {**snapshot.history.content, ref: Record(record_data(decision), readonly=True)}
    )
    snapshot.effective_view = None
    return event


def write_answer(root, address, chose, *, identity="reviewed", pending=False):
    snapshot = load(root)
    event = record_answer(snapshot, address, chose, identity=identity, pending=pending)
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
