"""Durable records recover operations between commits (ogy-vs8s)."""

from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from shutil import copytree
from typing import cast, override
from uuid import UUID

import any_yaml
import pytest
from tests.test_v3_writer import contents, creates, edit

from ogy.v3 import history_events, publication
from ogy.v3.history_events import new_event
from ogy.v3.inspections import fingerprint
from ogy.v3.model import Value, record_data, same_literal
from ogy.v3.snapshot import load
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch


def policy() -> dict[str, Value]:
    return {
        "kind": "decision",
        "id": "policy",
        "area": "shop",
        "options": [{"id": "five", "label": "Keep five days.", "sets": {"parameter/hold": {"value": 5}}}],
    }


def policy_content() -> dict[str, Value]:
    return {fingerprint(policy()): policy()}


def event(operation, before, after, **extra):
    data = {
        "operation": operation,
        "at": "2026-12-14T12:00:00+00:00",
        "where": "unknown",
        "by": "owner",
        "before": before,
        "after": after,
        **extra,
    }
    if operation == "answer":
        before["decision/policy"] = fingerprint(policy())
        after["decision/policy"] = fingerprint(policy())
        data.update(
            receipt={"cards": [], "meaning": "a" * 64, "targets": {}, "effects": {}, "authority": {}},
            choice={"decision": "decision/policy", "option": "five", "fills": {}},
            said="Keep the five-day hold.",
        )
    if operation in {"remove", "convert"}:
        data["reason"] = "The requirement changed."
    return data


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_successive_precommit_snapshots_are_recoverable_without_live_duplication(tmp_path, layout):
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    first = read_baseline(root)
    five = record_data(first.snapshot.entries["parameter/duration"])
    three_expected = {**five, "value": 3}
    transition = event("put", {"parameter/duration": fingerprint(five)}, {"parameter/duration": fingerprint(three_expected)})
    assert save_batch(root, first, edit(first.snapshot, 3), events={"five-to-three": transition}).can_save
    second = read_baseline(root)
    three = record_data(second.snapshot.entries["parameter/duration"])
    transition = event("put", {"parameter/duration": fingerprint(three)}, {"parameter/duration": fingerprint({**three, "value": 2})})
    assert save_batch(root, second, edit(second.snapshot, 2), events={"three-to-two": transition}).can_save
    loaded = load(root)
    assert not loaded.errors
    assert loaded.history.resolve("parameter/duration", fingerprint(five), loaded.entries) == five
    assert loaded.history.resolve("parameter/duration", fingerprint(three), loaded.entries) == three
    history = root / "history"
    assert len(list((history / "events").glob("*.yml"))) == 2
    assert {p.stem for p in (history / "content").glob("*.yml")} == {fingerprint(five), fingerprint(three)}
    for path in (history / "events").glob("*.yml"):
        raw = any_yaml.load_plain(path.read_text(encoding="utf-8"))
        assert isinstance(raw, dict) and "id" not in raw


@pytest.mark.parametrize("operation", ["put", "answer", "remove", "convert"])
@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_operation_specific_records_roundtrip_without_activating_answers(tmp_path, layout, operation):
    root = tmp_path / layout
    snapshot: dict[str, Value] = {"kind": "parameter", "id": "hold", "area": "shop", "value": 5, "unit": "days"}
    ref = fingerprint(snapshot)
    data = event(operation, {"parameter/hold": ref}, {"parameter/hold": None if operation == "remove" else ref})
    supplied: dict[str, Value] = {ref: snapshot}
    if operation == "answer":
        supplied.update(policy_content())
    result = save_batch(
        root, read_baseline(root, bootstrap=True), {"members": [], "inspection": {}}, events={"independent-event": data}, content=supplied
    )
    assert result.can_save
    loaded = load(root)
    assert not loaded.errors
    recovered = loaded.history.events["independent-event"].data
    assert all(recovered[key] == value for key, value in data.items())
    assert loaded.history.resolve("parameter/hold", ref, loaded.entries) == snapshot
    assert loaded.answers is None


@pytest.mark.parametrize("fault", ["fingerprint", "dangling", "orphan", "unknown-member", "missing-said", "bad-operation"])
def test_malformed_import_refuses_the_entire_save(tmp_path, fault):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    data = record_data(load(root).entries["parameter/duration"])
    ref = fingerprint(data)
    imported = event("answer", {"parameter/duration": ref}, {"parameter/duration": ref})
    history = root / "history"
    if fault == "fingerprint":
        any_yaml.replace(history / "content" / f"{'0' * 64}.yml", data)
    elif fault == "orphan":
        orphan = {**data, "value": 99}
        any_yaml.replace(history / "content" / f"{fingerprint(orphan)}.yml", orphan)
    else:
        if fault == "dangling":
            imported["before"] = {"parameter/missing": "0" * 64}
        elif fault == "unknown-member":
            imported["extra"] = True
        elif fault == "missing-said":
            del imported["said"]
        else:
            imported["operation"] = "forget"
        any_yaml.replace(history / "content" / f"{fingerprint(policy())}.yml", policy())
        any_yaml.replace(history / "events" / "bad.yml", imported)
    baseline = read_baseline(root)
    assert baseline.snapshot.errors
    before = contents(tmp_path)
    assert not save_batch(root, baseline, {"members": [], "inspection": {}}).can_save
    assert contents(tmp_path) == before


def test_unordered_answers_conflict_even_with_different_timestamps(tmp_path):
    root = tmp_path / "facts"
    data: dict[str, Value] = {"kind": "parameter", "id": "hold", "area": "shop", "value": 5}
    ref = fingerprint(data)
    any_yaml.replace(root / "parameter/hold.yml", data)
    any_yaml.replace(root / "decision/policy.yml", policy())
    first = event("answer", {"parameter/hold": ref}, {"parameter/hold": ref})
    second = {**first, "at": "2030-01-01T00:00:00+00:00"}
    for key, value in (("first", first), ("second", second)):
        any_yaml.replace(root / "history/events" / f"{key}.yml", value)
    assert any("conflict" in error.text for error in load(root).errors)
    second["supersedes"] = [{"event": "first", "target": target, "fields": []} for target in ("parameter/hold", "decision/policy")]
    any_yaml.replace(root / "history/events/second.yml", second)
    assert not load(root).errors


def test_import_publication_retains_five_day_baseline_and_rejects_event_replacement(tmp_path):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    five = record_data(baseline.snapshot.entries["parameter/duration"])
    ref = fingerprint(five)
    imported = event("answer", {"parameter/duration": ref}, {"parameter/duration": ref}, condition="pending", note="If stock allows.")
    # Import is structural storage, not an answer transaction or activation.
    result = save_batch(root, baseline, {"members": [], "inspection": {}}, events={"pending": imported}, content=policy_content())
    assert result.can_save
    reloaded = load(root)
    assert reloaded.history.resolve("parameter/duration", ref, reloaded.entries) == five
    before = contents(tmp_path)
    changed = deepcopy(imported)
    changed["said"] = "Replace the account."
    assert not save_batch(root, read_baseline(root), {"members": [], "inspection": {}}, events={"pending": changed}).can_save
    assert contents(tmp_path) == before


def test_revised_t1_retains_meaning_without_archiving_unreviewed_drafts(tmp_path):
    root = tmp_path / "entries"
    members = cast("Value", any_yaml.load_plain(Path("evals/T1-capture/revised/batch.yml").read_text(encoding="utf-8")))
    assert isinstance(members, list)
    batch: Value = {"members": members, "inspection": {"absent": [m["address"] for m in members if isinstance(m, dict)]}}
    assert save_batch(root, read_baseline(root, bootstrap=True), batch).can_save
    loaded = load(root)
    assert len(loaded.entries) == 38 and not loaded.errors
    assert not loaded.history.events
    assert not loaded.history.content


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("when", ["content", "event", "verify"])
def test_history_and_entries_rollback_together(tmp_path, monkeypatch, layout, when):
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    five = record_data(baseline.snapshot.entries["parameter/duration"])
    three = {**five, "value": 3}
    transition = event("put", {"parameter/duration": fingerprint(five)}, {"parameter/duration": fingerprint(three)})
    before = contents(tmp_path)
    original_write, original_reload = publication.write_new_bytes, publication.load_locked

    def write(path, raw):
        original_write(path, raw)
        if path.is_relative_to(root) and path.parent.name == ("content" if when == "content" else "events") and when != "verify":
            message = "injected history publication failure"
            raise RuntimeError(message)

    def verify(path, *args, **kwargs):
        result = original_reload(path, *args, **kwargs)
        if path == root and when == "verify":
            message = "injected history verification failure"
            raise RuntimeError(message)
        return result

    monkeypatch.setattr(publication, "write_new_bytes", write)
    monkeypatch.setattr(publication, "load_locked", verify)
    with pytest.raises(RuntimeError, match="injected history"):
        save_batch(root, baseline, edit(baseline.snapshot, 3), events={"transition": transition})
    assert contents(tmp_path) == before


def test_put_files_referenced_five_days_only_when_it_stops_being_live(tmp_path):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    five = record_data(baseline.snapshot.entries["parameter/duration"])
    data = event("answer", {"parameter/duration": fingerprint(five)}, {"parameter/duration": fingerprint(five)}, condition="pending")
    assert save_batch(root, baseline, {"members": [], "inspection": {}}, events={"pending": data}, content=policy_content()).can_save
    assert not (root / "history/content" / f"{fingerprint(five)}.yml").exists()
    baseline = read_baseline(root)
    assert save_batch(root, baseline, edit(baseline.snapshot, 3)).can_save
    loaded = load(root)
    assert not loaded.errors
    assert loaded.history.resolve("parameter/duration", fingerprint(five), loaded.entries) == five
    assert (root / "history/content" / f"{fingerprint(five)}.yml").exists()
    assert loaded.history.events["pending"].text("condition") == "pending"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("id", "repeated"),
        ("operation", "erase"),
        ("by", "someone"),
        ("by", []),
        ("at", "yesterday"),
        ("at", "2026-01-01T00:00:00"),
        ("where", None),
        ("before", []),
        ("after", {"parameter/duration": "wrong"}),
        ("after", {}),
        ("receipt", {}),
        ("receipt", None),
        ("said", None),
        ("said", ""),
        ("choice", {}),
        ("choice", {"decision": "parameter/duration", "option": "five"}),
        ("choice", {"decision": "decision/policy", "option": "missing"}),
        ("choice", {"decision": "decision/policy", "option": "five", "fills": []}),
        ("condition", "maybe"),
        ("delegated", "a-grant"),
        ("supersedes", "previous"),
        ("supersedes", [{"event": "missing", "target": "parameter/duration", "fields": []}]),
        ("supersedes", [{"event": "self", "target": "parameter/duration", "fields": []}]),
        ("supersedes", [{"event": "self", "target": "parameter/duration", "fields": ["value"]}]),
    ],
)
def test_malformed_event_imports_refuse_without_publishing(tmp_path, field, value):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    ref = fingerprint(record_data(baseline.snapshot.entries["parameter/duration"]))
    data = event("answer", {"parameter/duration": ref}, {"parameter/duration": ref})
    data[field] = value
    before = contents(tmp_path)
    result = save_batch(root, baseline, {"members": [], "inspection": {}}, events={"self": data}, content=policy_content())
    assert not result.can_save and any(f.check == "R1" for f in result.findings)
    assert contents(tmp_path) == before


def test_generated_event_identity_is_independent_and_content_is_readonly(monkeypatch):
    class FixedClock(datetime):
        @classmethod
        @override
        def now(cls, tz=None):
            return cls(2026, 12, 14, 12, tzinfo=UTC)

    identities = iter([UUID(int=1), UUID(int=2)])
    monkeypatch.setattr(history_events, "uuid4", lambda: next(identities))
    monkeypatch.setattr(history_events, "datetime", FixedClock)
    data: dict[str, Value] = {
        "operation": "put",
        "where": "unknown",
        "by": "agent",
        "before": {"parameter/hold": None},
        "after": {"parameter/hold": "0" * 64},
    }
    first, a = new_event(data)
    second, b = new_event(data)
    assert first != second and first != fingerprint(a.data)
    assert "id" not in a.data and "at" in a.data
    assert a.value("before") == b.value("before")
    changed = a.data
    changed["before"] = {}
    assert a.value("before") == {"parameter/hold": None}
    with pytest.raises(TypeError, match="read-only"):
        a.write("before", {})


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf"), -0.0, 0.0, "unknown", "a\x85b"])
def test_retained_literals_reuse_the_entry_fingerprint_owner(tmp_path, value):
    root = tmp_path / "facts"
    before: dict[str, Value] = {"kind": "parameter", "id": "hold", "area": "shop", "value": value}
    # Plain parameter values keep quoted unknown as a literal, as the existing reader does.
    any_yaml.replace(root / "parameter/hold.yml", before)
    baseline = read_baseline(root)
    stored = record_data(baseline.snapshot.entries["parameter/hold"])
    ref = fingerprint(stored)
    data = event("put", {"parameter/hold": ref}, {"parameter/hold": ref})
    assert save_batch(root, baseline, {"members": [], "inspection": {}}, events={"retained": data}).can_save
    baseline = read_baseline(root)
    batch: Value = {
        "members": [{"address": "parameter/hold", "patch": {"value": 2}}],
        "inspection": {"targets": [{"address": "parameter/hold", "seen": ref}]},
    }
    assert save_batch(root, baseline, batch).can_save
    loaded = load(root)
    recovered = loaded.history.resolve("parameter/hold", ref, loaded.entries)
    assert same_literal(stored, recovered) and fingerprint(recovered) == ref


def test_a_chain_orders_whole_events_with_an_unchanged_shared_target(tmp_path):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    five = record_data(baseline.snapshot.entries["parameter/duration"])
    area = record_data(baseline.snapshot.entries["area/work"])
    three, two = {**five, "value": 3}, {**five, "value": 2}
    first = event(
        "put",
        {"area/work": fingerprint(area), "parameter/duration": fingerprint(five)},
        {"area/work": fingerprint(area), "parameter/duration": fingerprint(three)},
    )
    second = event(
        "put",
        {"area/work": fingerprint(area), "parameter/duration": fingerprint(three)},
        {"area/work": fingerprint(area), "parameter/duration": fingerprint(two)},
    )
    assert save_batch(
        root, baseline, edit(baseline.snapshot, 2), events={"a": first, "b": second}, content={fingerprint(three): three}
    ).can_save


def test_pet_shop_pending_three_days_retains_the_five_day_baseline(tmp_path):
    root = tmp_path / "facts"
    copytree("tests/fixtures/v3/pet-shop", root)
    hold_path = root / "parameter/hold.yml"
    five = record_data(load(root).entries["parameter/hold"])
    five["value"] = 5
    any_yaml.replace(hold_path, five)
    baseline = read_baseline(root)
    decision = record_data(baseline.snapshot.entries["decision/hold-policy"])
    refs: dict[str, Value] = {"parameter/hold": fingerprint(five), "decision/hold-policy": fingerprint(decision)}
    approved = event("answer", {}, {})
    approved.update(before=refs, after=refs, choice={"decision": "decision/hold-policy", "option": "long", "fills": {}})
    pending = deepcopy(approved)
    pending.update(
        condition="pending",
        said="Three days could work if stock allows.",
        note="Stock availability remains a condition.",
        choice={"decision": "decision/hold-policy", "option": "short", "fills": {}},
        supersedes=[{"event": "five-days", "target": "parameter/hold", "fields": [["value"]]}],
    )
    assert save_batch(root, baseline, {"members": [], "inspection": {}}, events={"five-days": approved, "pending-three": pending}).can_save
    baseline = read_baseline(root)
    # Revising the candidate question cannot rewrite what either account refers to.
    patch: Value = {
        "members": [{"address": "decision/hold-policy", "patch": {"says": "How many calendar days may a reservation last?"}}],
        "inspection": {"targets": [{"address": "decision/hold-policy", "seen": fingerprint(decision)}]},
    }
    assert save_batch(root, baseline, patch).can_save
    loaded = load(root)
    assert not loaded.errors and loaded.entries["parameter/hold"].value("value") == 5
    assert loaded.history.resolve("parameter/hold", fingerprint(five), loaded.entries) == five
    assert loaded.history.resolve("decision/hold-policy", fingerprint(decision), loaded.entries) == decision
    assert loaded.history.events["pending-three"].text("condition") == "pending"


def test_content_import_reuses_live_content_and_existing_files_are_never_replaced(tmp_path, monkeypatch):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    five = record_data(baseline.snapshot.entries["parameter/duration"])
    ref = fingerprint(five)
    data = event("put", {"parameter/duration": ref}, {"parameter/duration": ref})
    assert save_batch(root, baseline, {"members": [], "inspection": {}}, events={"kept": data}, content={ref: five}).can_save
    assert not (root / "history/content" / f"{ref}.yml").exists()
    baseline = read_baseline(root)
    assert save_batch(root, baseline, edit(baseline.snapshot, 3)).can_save
    immutable = {path: path.read_bytes() for path in (root / "history").rglob("*.yml")}
    original = publication.write_new_bytes

    def create(path, raw):
        assert path not in immutable
        original(path, raw)

    monkeypatch.setattr(publication, "write_new_bytes", create)
    baseline = read_baseline(root)
    assert save_batch(root, baseline, edit(baseline.snapshot, 5), events={"kept": data}).can_save
    assert all(path.read_bytes() == raw for path, raw in immutable.items())
    assert load(root).history.resolve("parameter/duration", ref, load(root).entries) == five


@pytest.mark.parametrize("operation", ["remove", "convert"])
def test_loss_records_without_a_reason_are_refused(tmp_path, operation):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    ref = fingerprint(record_data(baseline.snapshot.entries["parameter/duration"]))
    data = event(operation, {"parameter/duration": ref}, {"parameter/duration": None if operation == "remove" else ref})
    del data["reason"]
    assert not save_batch(root, baseline, {"members": [], "inspection": {}}, events={"loss": data}).can_save


@pytest.mark.parametrize("delegated", [None, "rule/default-v1"])
def test_agent_answer_requires_authority_reference_but_does_not_activate(tmp_path, delegated):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    ref = fingerprint(record_data(baseline.snapshot.entries["parameter/duration"]))
    data = event("answer", {"parameter/duration": ref}, {"parameter/duration": ref}, by="agent")
    if delegated:
        data["delegated"] = delegated
    result = save_batch(root, baseline, {"members": [], "inspection": {}}, events={"account": data}, content=policy_content())
    assert result.can_save == bool(delegated)
    assert load(root).answers is None


@pytest.mark.parametrize("operation", ["replace", "remove"])
def test_publication_refuses_mutation_of_existing_history(tmp_path, operation):
    root = tmp_path / "entries"
    path = root / "history/events/kept.yml"
    any_yaml.replace(path, {"original": "immutable"})
    before = contents(tmp_path)
    changes: dict[Path, Value] = {path: {"changed": True}} if operation == "replace" else {}
    removed = {path} if operation == "remove" else set()
    with pytest.raises(publication.ReloadRefusedError, match="create-only"):
        publication.publish(root, changes, removed, lambda: load(root))
    assert contents(tmp_path) == before
