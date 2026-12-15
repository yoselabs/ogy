"""Durable records recover operations between commits (ogy-vs8s)."""

import os
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from shutil import copytree
from typing import cast, override
from uuid import UUID

import any_yaml
import pytest
from tests.test_v3_writer import contents, creates, edit

from ogy.v3 import history as history_module
from ogy.v3 import history_events, publication, publication_recovery, writer
from ogy.v3.assignments import effective_answers, prescriptions
from ogy.v3.history_events import new_event, seal_answer
from ogy.v3.inspections import fingerprint
from ogy.v3.model import Record, Value, record_data, same_literal
from ogy.v3.review_cards import review_cards
from ogy.v3.review_display import build_receipt
from ogy.v3.snapshot import Snapshot, load
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch


def policy() -> dict[str, Value]:
    return {
        "kind": "decision",
        "id": "policy",
        "area": "shop",
        "options": [{"id": "five", "label": "Keep five days."}],
    }


def policy_content() -> dict[str, Value]:
    return {fingerprint(policy()): policy()}


def event(operation, before, after, *, identity="pending", **extra):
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
            receipt=build_receipt(review_cards(Snapshot(entries={"decision/policy": Record(policy())}), ["decision/policy"])),
            choice={"decision": "decision/policy", "option": "five", "fills": {}},
            said="Keep the five-day hold.",
        )
    if operation in {"remove", "convert"}:
        data["reason"] = "The requirement changed."
    return seal_answer(identity, data) if operation == "answer" else data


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
    if operation == "answer":
        data["condition"] = "pending"
        data = seal_answer("independent-event", data)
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
    assert not effective_answers(loaded) and not prescriptions(loaded)


@pytest.mark.parametrize("fault", ["fingerprint", "dangling", "orphan", "unknown-member", "missing-said", "bad-operation"])
def test_malformed_import_refuses_the_entire_save(tmp_path, fault):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    data = record_data(load(root).entries["parameter/duration"])
    ref = fingerprint(data)
    imported = event("answer", {"parameter/duration": ref}, {"parameter/duration": ref}, identity="bad")
    history = root / "history"
    if fault == "fingerprint":
        any_yaml.replace(history / "content" / f"{'0' * 64}.yml", data)
    elif fault == "orphan":
        orphan = {**data, "value": 99}
        any_yaml.replace(history / "content" / f"{fingerprint(orphan)}.yml", orphan)
    else:
        if fault == "dangling":
            before_refs = imported["before"]
            assert isinstance(before_refs, dict)
            before_refs["parameter/duration"] = "0" * 64
        elif fault == "unknown-member":
            imported["extra"] = True
        elif fault == "missing-said":
            del imported["said"]
        else:
            imported["operation"] = "forget"
        any_yaml.replace(history / "content" / f"{fingerprint(policy())}.yml", policy())
        any_yaml.replace(history / "events" / "bad.yml", seal_answer("bad", imported))
    baseline = read_baseline(root)
    expected = {
        "fingerprint": "content filename does not match fingerprint",
        "dangling": "dangling history reference parameter/duration",
        "orphan": "orphan history content file",
        "unknown-member": "unknown or inapplicable event member",
        "missing-said": "answer requires a live paraphrase in said",
        "bad-operation": "event operation must be put, answer, remove or convert",
    }
    assert any(expected[fault] in error.text for error in baseline.snapshot.errors), baseline.snapshot.errors
    before = contents(tmp_path)
    refused = save_batch(root, baseline, {"members": [], "inspection": {}})
    assert not refused.can_save and any(expected[fault] in f.text for f in refused.findings), refused.findings
    assert contents(tmp_path) == before


def test_unordered_answers_conflict_even_with_different_timestamps(tmp_path):
    root = tmp_path / "facts"
    data: dict[str, Value] = {"kind": "parameter", "id": "hold", "area": "shop", "value": 5}
    ref = fingerprint(data)
    any_yaml.replace(root / "parameter/hold.yml", data)
    any_yaml.replace(root / "decision/policy.yml", policy())
    first = event("answer", {"parameter/hold": ref}, {"parameter/hold": ref}, identity="first")
    second = seal_answer("second", {**first, "at": "2030-01-01T00:00:00+00:00"})
    for key, value in (("first", first), ("second", second)):
        any_yaml.replace(root / "history/events" / f"{key}.yml", value)
    assert any("conflict" in error.text for error in load(root).errors)
    second["supersedes"] = [{"event": "first", "target": target, "fields": []} for target in ("parameter/hold", "decision/policy")]
    any_yaml.replace(root / "history/events/second.yml", seal_answer("second", second))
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
    changed = seal_answer("pending", changed)
    refused = save_batch(root, read_baseline(root), {"members": [], "inspection": {}}, events={"pending": changed})
    assert not refused.can_save and any("immutable event conflict: pending" in finding.text for finding in refused.findings)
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
    original_link, original_reload = os.link, publication.load_locked

    def link(source, destination, *args, **kwargs):
        original_link(source, destination, *args, **kwargs)
        path = Path(destination)
        if path.is_relative_to(root) and path.parent.name == ("content" if when == "content" else "events") and when != "verify":
            message = "injected history publication failure"
            raise RuntimeError(message)

    def verify(path, *args, **kwargs):
        result = original_reload(path, *args, **kwargs)
        if path == root and when == "verify":
            message = "injected history verification failure"
            raise RuntimeError(message)
        return result

    monkeypatch.setattr(os, "link", link)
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
    ("field", "value", "expected"),
    [
        ("id", "repeated", "unknown or inapplicable event member"),
        ("operation", "erase", "event operation must be"),
        ("by", "someone", "by must identify owner or agent"),
        ("by", [], "by must identify owner or agent"),
        ("at", "yesterday", "Invalid isoformat string"),
        ("at", "2026-01-01T00:00:00", "at must include a timezone"),
        ("where", None, "where must be session text"),
        ("before", [], "before and after must be address-to-fingerprint mappings"),
        ("after", {"parameter/duration": "wrong"}, "invalid content reference"),
        ("after", {}, "before and after must name the same nonempty target set"),
        ("receipt", {}, "receipt requires five members and display"),
        ("receipt", None, "answer requires a receipt mapping"),
        ("said", None, "answer requires a live paraphrase"),
        ("said", "", "answer requires a live paraphrase"),
        ("choice", {}, "invalid choice members"),
        ("choice", {"decision": "parameter/duration", "option": "five"}, "invalid choice decision"),
        ("choice", {"decision": "decision/policy", "option": "missing"}, "dangling answer choice option"),
        ("choice", {"decision": "decision/policy", "option": "five", "fills": []}, "choice fills must be a mapping"),
        ("condition", "maybe", "invalid event condition"),
        ("delegated", "a-grant", "owner answers cannot claim delegated authority"),
        ("delegated", None, "owner answers cannot claim delegated authority"),
        ("supersedes", "previous", "supersedes must be a list"),
        ("supersedes", [{"event": "missing", "target": "parameter/duration", "fields": []}], "dangling supersedes reference"),
        ("supersedes", [{"event": "self", "target": "parameter/duration", "fields": []}], "history precedence cycle"),
        (
            "supersedes",
            [{"event": "self", "target": "parameter/duration", "fields": ["value"]}],
            "superseded fields must be nonempty text paths",
        ),
    ],
)
def test_malformed_event_imports_refuse_without_publishing(tmp_path, field, value, expected):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    ref = fingerprint(record_data(baseline.snapshot.entries["parameter/duration"]))
    data = event("answer", {"parameter/duration": ref}, {"parameter/duration": ref})
    data[field] = value
    data = seal_answer("self", data)
    before = contents(tmp_path)
    result = save_batch(root, baseline, {"members": [], "inspection": {}}, events={"self": data}, content=policy_content())
    assert not result.can_save and any(f.check == "R1" and expected in f.text for f in result.findings), result.findings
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
    approved["receipt"] = build_receipt(review_cards(baseline.snapshot, ["decision/hold-policy"]))
    pending = deepcopy(approved)
    pending.update(
        condition="pending",
        said="Three days could work if stock allows.",
        note="Stock availability remains a condition.",
        choice={"decision": "decision/hold-policy", "option": "short", "fills": {}},
        supersedes=[{"event": "five-days", "target": "parameter/hold", "fields": [["value"]]}],
    )
    approved, pending = seal_answer("five-days", approved), seal_answer("pending-three", pending)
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
    original = publication_recovery.write_new_bytes

    def create(path, raw):
        assert path not in immutable
        original(path, raw)

    monkeypatch.setattr(publication_recovery, "write_new_bytes", create)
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
    refused = save_batch(root, baseline, {"members": [], "inspection": {}}, events={"loss": data})
    assert not refused.can_save and any("removal or conversion requires reason" in f.text for f in refused.findings), refused.findings


@pytest.mark.parametrize("delegated", [None, "rule/default-v1"])
def test_agent_answer_refuses_missing_and_unimplemented_rule_bases(tmp_path, delegated):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    ref = fingerprint(record_data(baseline.snapshot.entries["parameter/duration"]))
    data = event("answer", {"parameter/duration": ref}, {"parameter/duration": ref}, by="agent", condition="pending")
    if delegated:
        data["delegated"] = delegated
    data = seal_answer("account", data)
    result = save_batch(root, baseline, {"members": [], "inspection": {}}, events={"account": data}, content=policy_content())
    expected = "every agent answer requires delegated authority" if delegated is None else "missing displayed authority basis"
    assert not result.can_save and any(expected in finding.text for finding in result.findings)
    assert not effective_answers(load(root)) and not prescriptions(load(root))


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


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("phase", ["inspection", "locked-read", "staging"])
@pytest.mark.parametrize(
    ("failure", "directory"),
    [("enumeration", path) for path in (".", "history", "history/events", "history/content")]
    + [("classification", path) for path in ("history", "history/events", "history/content")]
    + [("root-classification", ".")],
)
def test_discovery_failure_refuses_before_publication_and_retains_baseline(tmp_path, monkeypatch, layout, phase, *, failure, directory):
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    live_policy: dict[str, Value] = {
        "kind": "decision",
        "id": "policy",
        "area": "work",
        "options": [{"id": "five", "sets": {"parameter/duration": {"value": 5}}}],
    }
    any_yaml.replace(root / "decision/policy.yml", live_policy)
    baseline = read_baseline(root)
    ref = fingerprint(record_data(baseline.snapshot.entries["parameter/duration"]))
    account = event("answer", {"parameter/duration": ref}, {"parameter/duration": ref})
    account["before"] = {"parameter/duration": ref, "decision/policy": fingerprint(live_policy)}
    account["after"] = {"parameter/duration": ref, "decision/policy": fingerprint(live_policy)}
    account["receipt"] = build_receipt(review_cards(baseline.snapshot, ["decision/policy"]))
    account = seal_answer("approved", account)
    assert save_batch(root, baseline, {"members": [], "inspection": {}}, events={"approved": account}).can_save
    (root / "history/content").mkdir(exist_ok=True)
    baseline = read_baseline(root)
    batch: Value = {
        "members": [{"address": "area/work", "patch": {"says": "Independent edit."}}],
        "inspection": {"targets": [{"address": "area/work", "seen": fingerprint(record_data(baseline.snapshot.entries["area/work"]))}]},
    }
    before = contents(tmp_path)
    original_scandir, original_publish = os.scandir, writer.publish
    original_stat, original_lstat = Path.stat, Path.lstat
    scans, published = 0, []
    root_checks = 0

    def classify_root(path, *args, **kwargs):
        nonlocal root_checks
        if path == root and failure == "root-classification":
            root_checks += 1
            if root_checks >= (2 if phase == "staging" else 1):
                raise OSError(5, "injected root classification failure", str(path))
        return original_stat(path, *args, **kwargs)

    def classify_entry(path, *args, **kwargs):
        active = scans >= (2 if phase == "staging" else 1)
        if failure == "classification" and path == root / directory and active:
            raise PermissionError(13, "injected classification failure", str(path))
        return original_lstat(path, *args, **kwargs)

    def enumerate_directory(path):
        nonlocal scans
        if not isinstance(path, int):
            current = Path(path)
            if current == root:
                scans += 1
            active = scans >= (2 if phase == "staging" else 1)
            if failure == "enumeration" and current == root / directory and active:
                raise PermissionError(13, "injected enumeration failure", str(current))
        return original_scandir(path)

    def publish(*args, **kwargs):
        published.append(True)
        return original_publish(*args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(os, "scandir", enumerate_directory)
        patch.setattr(Path, "stat", classify_root)
        patch.setattr(Path, "lstat", classify_entry)
        patch.setattr(writer, "publish", publish)
        if phase == "inspection":
            baseline = read_baseline(root)
            assert baseline.snapshot.errors
        result = save_batch(root, baseline, batch)
        assert not result.can_save and not published
        assert any("injected" in finding.text for finding in result.findings)
    assert contents(tmp_path) == before
    recovered = load(root)
    assert not recovered.errors and "approved" in recovered.history.events
    assert recovered.entries["parameter/duration"].value("value") == 5


@pytest.mark.parametrize("transitions", [[(5, 5), (5, 3)], [(5, 3), (5, 5)], [(5, 3), (3, 3)]])
def test_unchanged_account_cannot_order_a_competing_change(tmp_path, transitions):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    five = record_data(baseline.snapshot.entries["parameter/duration"])
    versions = {value: {**five, "value": value} for pair in transitions for value in pair}
    events: dict[str, Value] = {
        f"event-{index}": event("put", {"parameter/duration": fingerprint(versions[a])}, {"parameter/duration": fingerprint(versions[b])})
        for index, (a, b) in enumerate(transitions)
    }
    result = save_batch(
        root, baseline, {"members": [], "inspection": {}}, events=events, content={fingerprint(value): value for value in versions.values()}
    )
    assert not result.can_save and any("fork" in f.text or "conflict" in f.text for f in result.findings)


def test_reversal_cannot_hide_a_shared_baseline_fork(tmp_path):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    five = record_data(baseline.snapshot.entries["parameter/duration"])
    versions = {value: {**five, "value": value} for value in (5, 3, 2)}
    events: dict[str, Value] = {
        key: event("put", {"parameter/duration": fingerprint(versions[a])}, {"parameter/duration": fingerprint(versions[b])})
        for key, a, b in (("a", 5, 3), ("b", 3, 5), ("c", 5, 2))
    }
    second = events["b"]
    assert isinstance(second, dict)
    second["supersedes"] = [{"event": "a", "target": "parameter/duration", "fields": []}]
    supplied: dict[str, Value] = {fingerprint(value): value for value in versions.values()}
    result = save_batch(root, baseline, {"members": [], "inspection": {}}, events=events, content=supplied)
    assert not result.can_save and any("fork" in f.text for f in result.findings)
    third = events["c"]
    assert isinstance(third, dict)
    third["supersedes"] = [{"event": "b", "target": "parameter/duration", "fields": []}]
    assert save_batch(root, baseline, {"members": [], "inspection": {}}, events=events, content=supplied).can_save


def test_put_cannot_disguise_an_unexplained_removal(tmp_path):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    ref = fingerprint(record_data(baseline.snapshot.entries["parameter/duration"]))
    data = event("put", {"parameter/duration": ref}, {"parameter/duration": None})
    result = save_batch(root, baseline, {"members": [], "inspection": {}}, events={"loss": data})
    assert not result.can_save and any("put" in f.text and "remov" in f.text for f in result.findings)


@pytest.mark.parametrize("operation", ["answer", "convert", "remove"])
def test_explained_and_reviewed_removal_records_remain_importable(tmp_path, operation):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    five = record_data(baseline.snapshot.entries["parameter/duration"])
    ref = fingerprint(five)
    data = event(operation, {"parameter/duration": ref}, {"parameter/duration": None}, identity="loss")
    supplied = policy_content() if operation == "answer" else {}
    # Importing a removal does not remove a live entry; the reservation makes its reuse invalid.
    before = contents(root)
    refused = save_batch(root, baseline, {"members": [], "inspection": {}}, events={"loss": data}, content=supplied)
    assert not refused.can_save and any("identity duration is already used or reserved" in f.text for f in refused.findings), (
        refused.findings
    )
    assert contents(root) == before
    (root / "parameter/duration.yml").unlink()
    supplied[ref] = five
    assert save_batch(root, read_baseline(root), {"members": [], "inspection": {}}, events={"loss": data}, content=supplied).can_save
    loaded = load(root)
    assert loaded.history.resolve("parameter/duration", ref, loaded.entries) == five
    assert loaded.history.events["loss"].value("after") == data["after"]


@pytest.mark.parametrize("explicit", [False, True])
def test_two_event_reversal_requires_explicit_order(tmp_path, explicit):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    five = record_data(baseline.snapshot.entries["parameter/duration"])
    three = {**five, "value": 3}
    a, b = fingerprint(five), fingerprint(three)
    first = event("put", {"parameter/duration": a}, {"parameter/duration": b})
    second = event("put", {"parameter/duration": b}, {"parameter/duration": a})
    if explicit:
        second["supersedes"] = [{"event": "a", "target": "parameter/duration", "fields": []}]
    result = save_batch(root, baseline, {"members": [], "inspection": {}}, events={"a": first, "b": second}, content={b: three})
    assert result.can_save == explicit
    if not explicit:
        assert any("history conflict: ambiguous before/after fork cycle" in f.text for f in result.findings), result.findings


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("existing_directory", [False, True])
def test_rollback_preserves_an_independently_created_future_immutable_destination(tmp_path, monkeypatch, layout, existing_directory):
    root = tmp_path / layout
    paths = [root / "history/events" / f"{key}.yml" for key in ("a", "b")]
    if existing_directory:
        paths[0].parent.mkdir(parents=True)
    original = os.link

    def create(source, destination, *args, **kwargs):
        original(source, destination, *args, **kwargs)
        if Path(destination) == paths[0]:
            paths[1].write_bytes(b"independently created")
            message = "injected failure before second creation"
            raise RuntimeError(message)

    monkeypatch.setattr(os, "link", create)
    changes: dict[Path, Value] = {path: {"account": path.stem} for path in paths}
    with pytest.raises(RuntimeError, match="before second creation"):
        publication.publish(root, changes, set(), lambda: load(root))
    assert not paths[0].exists()
    assert paths[1].read_bytes() == b"independently created"


@pytest.mark.parametrize("boundary", ["before-create", "after-create"])
def test_rollback_preserves_foreign_immutable_files_even_with_identical_bytes(tmp_path, monkeypatch, boundary):
    root = tmp_path / "facts"
    path = root / "history/events/one.yml"
    payload: Value = {"account": "one"}
    expected = any_yaml.dump(payload).encode("utf-8")
    original = os.link

    def link(source, destination, *args, **kwargs):
        if Path(destination) != path:
            return original(source, destination, *args, **kwargs)
        if boundary == "after-create":
            original(source, destination, *args, **kwargs)
            path.unlink()
        path.write_bytes(expected)
        message = "injected independent producer"
        raise RuntimeError(message)

    monkeypatch.setattr(os, "link", link)
    with pytest.raises(RuntimeError, match="independent producer"):
        publication.publish(root, {path: payload}, set(), lambda: load(root))
    assert path.read_bytes() == expected
    assert {p for p in root.rglob("*") if p.is_file()} == {path}


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_failure_after_witness_cleanup_still_rolls_back_publication(tmp_path, monkeypatch, layout):
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    five = record_data(baseline.snapshot.entries["parameter/duration"])
    three = {**five, "value": 3}
    transition = event("put", {"parameter/duration": fingerprint(five)}, {"parameter/duration": fingerprint(three)})
    before = contents(tmp_path)
    original = publication.tempfile.TemporaryDirectory.cleanup
    failures = []

    def cleanup(temporary):
        original(temporary)
        if Path(temporary.name).name.startswith(".ogy-v3-owned-"):
            message = "injected post-cleanup failure"
            failure = RuntimeError(message)
            failures.append(failure)
            raise failure

    monkeypatch.setattr(publication.tempfile.TemporaryDirectory, "cleanup", cleanup)
    # The number of cleanup failures may vary; require every original exception below.
    with pytest.raises(Exception, match=r"post-cleanup failure|could not remove private witness directories") as caught:
        save_batch(root, baseline, edit(baseline.snapshot, 3), events={"changed": transition})
    pending: list[BaseException] = [caught.value]
    observed: list[BaseException] = []
    while pending:
        error = pending.pop()
        if isinstance(error, BaseExceptionGroup):
            pending.extend(error.exceptions)
        else:
            observed.append(error)
    assert len(observed) == len(failures) and all(any(error is failure for error in observed) for failure in failures)
    assert contents(tmp_path) == before


@pytest.mark.parametrize("source", ["import", "files", "later-import"])
def test_event_imports_refuse_filesystem_identity_collisions(tmp_path, source):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    events: dict[str, Value] = {
        key: event(
            "put",
            {address: fingerprint(record_data(baseline.snapshot.entries[address]))},
            {address: fingerprint(record_data(baseline.snapshot.entries[address]))},
        )
        for key, address in (("one", "parameter/duration"), ("One", "area/work"))
    }
    if source == "files":
        for key, value in events.items():
            any_yaml.replace(root / "history/events" / f"{key}.yml", value)
        assert any("collision" in error.text for error in load(root).errors)
    else:
        if source == "later-import":
            assert save_batch(root, baseline, {"members": [], "inspection": {}}, events={"one": events.pop("one")}).can_save
            baseline = read_baseline(root)
        refused = save_batch(root, baseline, {"members": [], "inspection": {}}, events=events)
        assert not refused.can_save and any("event file identity collision" in f.text for f in refused.findings), refused.findings


def test_independent_events_are_indexed_without_pairwise_reference_scans(monkeypatch):
    entries = {
        f"parameter/p{index}": history_module.Record({"kind": "parameter", "id": f"p{index}", "area": "work", "value": index})
        for index in range(40)
    }
    events = {
        f"event-{index}": history_events.read_event(
            f"event-{index}", event("put", {address: None}, {address: fingerprint(record_data(value))})
        )
        for index, (address, value) in enumerate(entries.items())
    }
    history = history_module.History(events, {})
    original, calls = history_module.references, []

    def reference(value):
        calls.append(True)
        return original(value)

    monkeypatch.setattr(history_module, "references", reference)
    history_module.validate_history(history, entries)
    assert len(calls) <= 8 * len(events)
