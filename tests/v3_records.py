"""Mutable fixture patches use the typed effects accessor, preserving deletion null."""

import json
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from shutil import copy2, copytree
from tempfile import TemporaryDirectory
from unittest.mock import patch as mock_patch

import any_yaml

from ogy.adapters.cli import run
from ogy.effective import postponement
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Record, Value, literal_data
from ogy.entries.records import record_data, thaw_value
from ogy.events import history_events
from ogy.events.bases import event_bases
from ogy.events.history import History
from ogy.review.review_cards import review_cards
from ogy.review.review_display import build_receipt
from ogy.storage.path_inspection import document_root
from ogy.storage.snapshot import Snapshot, base_path, load
from ogy.write import answers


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


def tomorrow() -> str:
    """A date a postponement accepts."""
    return (postponement.now() + timedelta(days=1)).date().isoformat()


def record_answer(snapshot, address, chose, *, identity="reviewed", pending=False, synthetic=False):
    """Effective and pending fixtures use the live builder; only synthetic history (superseded, incomplete) is built by hand."""
    if synthetic:
        return synthetic_answer(snapshot, address, chose, identity=identity, pending=pending)
    receipt = build_receipt(review_cards(snapshot, [address]))
    data, content = answers.answer_data(
        snapshot,
        Record({"decision": address, "option": chose, **({"until": tomorrow()} if pending else {})}),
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
    # A rewritten fixture event must not follow its own earlier version.
    others = History({key: value for key, value in snapshot.history.events.items() if key != identity}, snapshot.history.content)
    event = fixture_event(
        event_bases(
            replace(snapshot, history=others),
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
    write_history(root, snapshot, events={identity: event}, prune=True)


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
        if base_path(root).exists():
            copy2(base_path(root), base_path(target))
        return load(target)


def command_answer(root, decision, option, *, by="owner", delegated=None, fills=None, meaning=None, said="Use this choice."):
    supplied = {decision: fills} if fills else None
    display = review_cards(load(root), [decision], fills=supplied)
    arguments = ["answer", str(root), decision, option, "--seen", meaning or display.fingerprint, "--said", said, "--by", by]
    if delegated:
        arguments.extend(["--delegated", delegated])
    if fills:
        arguments.extend(["--fills", json.dumps(fills)])
    return run(arguments)


def choose(
    root, option="three", *, decision="decision/policy", seen=None, pending=None, note=None, by="owner", delegated=None, review_always=True
):
    choice = {"decision": decision, **({} if option is None else {"option": option})}
    if pending:
        choice["until"] = tomorrow()
    if note is not None:
        choice["note"] = note
    display = review_cards(load(root), [decision]) if review_always or not seen else None
    meaning = seen or (display.fingerprint if display is not None else None)
    assert meaning is not None
    return answers.answer_batch(root, [choice], meaning, said="Use the selected policy.", by=by, delegated=delegated)


def write_history(root, snapshot, *, events=None, prune=False):
    selected = snapshot.history.events if events is None else events
    for identity, event in selected.items():
        any_yaml.replace(root / "history/events" / f"{identity}.yml", literal_data(record_data(event)))
    used = {
        ref
        for event in snapshot.history.events.values()
        for side in ("before", "after")
        for ref in event.child(side).data.values()
        if isinstance(ref, str)
    }
    if prune:
        for path in (root / "history/content").glob("*.yml"):
            if path.stem not in used:
                path.unlink()
    for ref in used:
        entry = snapshot.history.content.get(ref)
        if entry:
            any_yaml.replace(root / "history/content" / f"{ref}.yml", literal_data(record_data(entry)))


def copy_frozen_fixture(source: Path, destination: Path, *, reviewed: bool = True, dirs_exist_ok: bool = False) -> Path:
    project = Path(__file__).parents[1]
    root = document_root(destination)
    if source.is_file():
        copytree(project / "tests/fixtures/v3/delegate-missing/entries", root, dirs_exist_ok=dirs_exist_ok)
        data = any_yaml.load_plain(source.read_text(encoding="utf-8"))
        assert isinstance(data, dict)
        target = root / f"{data['kind']}/{data['id']}.yml"
        target.parent.mkdir(exist_ok=True)
        copy2(source, target)
        if reviewed and source.stem in {"accepted", "second"}:
            write_answer(root, f"decision/{data['id']}", "accept", identity=f"fixture-{source.stem}")
        return root
    if (source / "entries").is_dir():
        source = source / "entries"
    copytree(source, root, dirs_exist_ok=dirs_exist_ok)
    if (source.parent / "base.yml").is_file():
        copy2(source.parent / "base.yml", base_path(root))
    return root
