"""ogy-6eq0 / C19: placement is a fact of the creating answer event; replay omits area and move owns it afterwards."""

from dataclasses import fields, replace
from typing import cast

import any_yaml
from tests.review.test_v3_history_review import account, seed
from tests.write.test_v3_mutations import inspected
from tests.write.test_v3_writer import contents

from ogy.check.checks import check
from ogy.effective import links
from ogy.effective.assignments import effective_snapshot
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import EffectiveAnswer, Record, Value, record_data
from ogy.events.bases import event_bases
from ogy.events.history import extend_history
from ogy.events.history_events import seal_answer
from ogy.review.review_cards import review_cards
from ogy.review.review_display import build_receipt
from ogy.storage.history_write import resolve_history
from ogy.storage.snapshot import Snapshot, load
from ogy.storage.storage import read_baseline
from ogy.write import protection
from ogy.write.transactions import preview_batch
from ogy.write.writer import save_batch

CREATED: dict[str, Value] = {"area": "work", "value": 7, "unit": "days", "because": ["pain/need"]}
FRESH = "parameter/fresh"


def resealed(events):
    """The answer events as the writer boundary seals them: every edit above changes the content the binding covers."""
    return {
        key: seal_answer(key, {name: item for name, item in event.items() if name != "binding"})
        if event.get("operation") == "answer"
        else event
        for key, event in events.items()
    }


def save(root, baseline, batch, *, events=None, **kwargs):
    return save_batch(root, baseline, batch, events=resealed(events or {}), **kwargs)


def shop(root, *, sets=None):
    seed(root, options=[{"id": "choose", "sets": sets or {FRESH: CREATED}}])
    any_yaml.replace(root / "area/shop.yml", {"id": "shop", "kind": "area", "area": "shop", "says": "Shop."})
    return read_baseline(root)


def creation(snapshot, *, pending=False, decision="decision/policy", entry=CREATED, **choice):
    event = account(snapshot, decision=decision, chose="choose", pending=pending, include_duration=False)
    event["before"] = {**cast("dict[str, Value]", event["before"]), FRESH: None}
    event["after"] = {**cast("dict[str, Value]", event["after"]), FRESH: fingerprint({"kind": "parameter", "id": "fresh", **entry})}
    if choice:
        event["choice"] = {**cast("dict[str, Value]", event["choice"]), **choice}
        event["receipt"] = build_receipt(review_cards(snapshot, [decision], fills={decision: choice.get("fills", {})}))
    return event_bases(snapshot, event, initializes=frozenset() if pending else frozenset({FRESH}))


def create_member(entry=CREATED) -> Value:
    return {
        "members": [
            {"address": FRESH, "create": entry},
            {"address": "decision/consumer", "create": {"area": "work", "uses": [FRESH], "because": ["pain/need"]}},
        ],
        "inspection": {"absent": [FRESH, "decision/consumer"]},
    }


def saved_creation(root, **kwargs):
    baseline = shop(root)
    result = save(root, baseline, create_member(), events={"accepted": creation(baseline.snapshot, **kwargs)})
    assert result.can_save, result.findings
    return load(root)


def r1(snapshot):
    return [finding for finding in check(snapshot) if finding.check == "R1"]


def test_1_effective_create_with_area_saves_reloads_clean(tmp_path):
    loaded = saved_creation(tmp_path / "entries")
    assert not loaded.errors
    assert record_data(loaded.entries[FRESH]) == {"kind": "parameter", "id": "fresh", **CREATED}
    assert not r1(loaded)


def test_2_pending_answer_without_member_keeps_the_entry_absent_and_a_pending_create_is_refused(tmp_path):
    root = tmp_path / "entries"
    baseline = shop(root)
    pending = creation(baseline.snapshot, pending=True)
    refused = save(root, baseline, create_member(), events={"accepted": pending})
    assert not refused.can_save
    event = account(baseline.snapshot, chose="choose", pending=True, include_duration=False)
    event["before"] = {**cast("dict[str, Value]", event["before"]), FRESH: None}
    event["after"] = {**cast("dict[str, Value]", event["after"]), FRESH: None}
    kept = save(root, baseline, {"members": [], "inspection": {}}, events={"waiting": event})
    assert kept.can_save, kept.findings
    assert FRESH not in load(root).entries


def test_3_move_afterwards_keeps_live_and_effective_area_in_agreement(tmp_path):
    root = tmp_path / "entries"
    saved_creation(root)
    baseline = read_baseline(root)
    moved = save(root, baseline, inspected(baseline.snapshot, FRESH, "move", {"area": "shop"}))
    assert moved.can_save, moved.findings
    loaded = load(root)
    assert record_data(loaded.entries[FRESH])["area"] == "shop"
    assert record_data(effective_snapshot(loaded).entries[FRESH])["area"] == "shop"
    assert not r1(loaded)
    assert not [finding for finding in check(loaded) if finding.subject == FRESH]


def test_4_a_label_edit_of_the_creating_option_stays_clean(tmp_path):
    root = tmp_path / "entries"
    saved_creation(root)
    baseline = read_baseline(root)
    options: Value = [{"id": "choose", "label": "Create it", "sets": {FRESH: CREATED}}]
    edited = save(root, baseline, inspected(baseline.snapshot, "decision/policy", "patch", {"options": options}))
    assert not [finding for finding in edited.findings if finding.check == "R1"]
    assert not r1(load(root))


def test_5_a_fill_on_another_field_passes_creation_and_move(tmp_path):
    root = tmp_path / "entries"
    filled: dict[str, Value] = {**CREATED, "value": {"fill": "amount"}}
    baseline = shop(root, sets={FRESH: filled})
    entry = {**CREATED, "value": 7}
    event = creation(baseline.snapshot, entry=entry, fills={"amount": 7})
    created = save(root, baseline, create_member(entry), events={"accepted": event})
    assert created.can_save, created.findings
    after = read_baseline(root)
    moved = save(root, after, inspected(after.snapshot, FRESH, "move", {"area": "shop"}))
    assert moved.can_save, moved.findings
    assert not r1(load(root))


def test_6_the_identical_option_on_a_second_decision_is_refused(tmp_path):
    root = tmp_path / "entries"
    saved_creation(root)
    other = {
        "kind": "decision",
        "id": "other",
        "area": "work",
        "because": ["pain/need"],
        "options": [{"id": "choose", "sets": {FRESH: CREATED}}],
    }
    any_yaml.replace(root / "decision/other.yml", other)
    assert r1(load(root))


def test_7_two_imported_creations_of_one_target_are_refused_by_name(tmp_path):
    root = tmp_path / "entries"
    shop(root)
    options = [{"id": "choose", "sets": {FRESH: CREATED}}]
    any_yaml.replace(root / "decision/other.yml", {"kind": "decision", "id": "other", "area": "work", "options": options})
    baseline = read_baseline(root)
    first = creation(baseline.snapshot)
    second = {**creation(baseline.snapshot, decision="decision/other"), "at": "2026-12-14T13:00:00+00:00"}
    result = save(root, baseline, create_member(), events={"first": first, "second": second})
    assert not result.can_save
    assert any(FRESH in finding.text for finding in result.findings), result.findings


def test_8_a_value_patch_of_the_created_entry_is_refused_as_on_an_ordinary_answer_target(tmp_path):
    root = tmp_path / "entries"
    saved_creation(root)
    baseline = read_baseline(root)
    patched = save(root, baseline, inspected(baseline.snapshot, FRESH, "patch", {"value": 9}))
    other = tmp_path / "ordinary" / "entries"
    seed(other)
    plain = read_baseline(other)
    event = account(plain.snapshot)
    assert save(other, plain, {"members": [], "inspection": {}}, events={"accepted": event}).can_save
    after = read_baseline(other)
    ordinary = save(other, after, inspected(after.snapshot, "parameter/duration", "patch", {"value": 9}))
    assert patched.can_save is ordinary.can_save


def test_10_the_snapshot_gains_no_field_for_placement():
    """Creation is derived from history; a Snapshot field about it would be a second version of that fact."""
    assert not [field.name for field in fields(Snapshot) if any(word in field.name for word in ("creat", "place", "area", "origin_of"))]


def test_retained_creation_never_overwrites_an_out_of_band_live_edit(tmp_path):
    root = tmp_path / "entries"
    saved_creation(root)
    initial = read_baseline(root)
    assert save(root, initial, inspected(initial.snapshot, FRESH, "move", {"area": "shop"})).can_save
    any_yaml.replace(root / "parameter/fresh.yml", {"kind": "parameter", "id": "fresh", **CREATED, "area": "shop", "value": 9})
    baseline = read_baseline(root)
    before = contents(root)
    result = save(root, baseline, inspected(baseline.snapshot, "area/work", "patch", {"says": "Updated work."}))
    assert not result.can_save, result.findings
    assert contents(root) == before
    assert load(root).entries[FRESH].value("value") == 9


def test_second_answer_to_the_creating_option_cannot_reuse_its_placement_exemption(tmp_path):
    root = tmp_path / "entries"
    saved_creation(root)
    baseline = read_baseline(root)
    event = account(baseline.snapshot, chose="choose", include_duration=False)
    before = record_data(baseline.snapshot.entries[FRESH])
    after = {**before, "says": "An added description."}
    event["before"] = {**cast("dict[str, Value]", event["before"]), FRESH: fingerprint(before)}
    event["after"] = {**cast("dict[str, Value]", event["after"]), FRESH: fingerprint(after)}
    original = contents(root)
    result = save(root, baseline, inspected(baseline.snapshot, FRESH, "patch", {"says": after["says"]}), events={"second": event})
    assert not result.can_save, result.findings
    assert any(f.check == "R1" for f in result.findings)
    assert contents(root) == original


def test_ordinary_patch_cannot_move_a_created_entry(tmp_path):
    root = tmp_path / "entries"
    saved_creation(root)
    baseline = read_baseline(root)
    before = contents(root)
    result = save(root, baseline, inspected(baseline.snapshot, FRESH, "patch", {"area": "shop"}))
    assert not result.can_save, result.findings
    assert any(f.check == "R3" for f in result.findings)
    assert contents(root) == before


def test_explicit_answer_cannot_borrow_another_decisions_creation_event_id(tmp_path):
    snapshot = saved_creation(tmp_path / "entries")
    option = Record({"id": "choose", "sets": {FRESH: {"area": "shop"}}})
    snapshot = replace(snapshot, answers=(EffectiveAnswer("accepted", "decision/other", option),))
    findings = check(snapshot)
    assert any(f.check == "R1" and "decision/other" in f.subject for f in findings), findings


def test_save_capable_preview_uses_incoming_creation_history_in_storage_check(tmp_path):
    baseline = shop(tmp_path / "entries")
    history = extend_history(baseline.snapshot.history, resealed({"accepted": creation(baseline.snapshot)}), {})
    preview = preview_batch(baseline.snapshot, create_member(), preview_only=True, creation_history=history)
    assert preview.snapshot is not None, preview.findings
    saving = preview_batch(baseline.snapshot, create_member(), preview_only=False, creation_history=history)
    assert saving.can_save, saving.findings
    assert saving.findings == preview.findings


def test_import_validation_reconstructs_initial_placement_in_its_intermediate_projection(tmp_path, monkeypatch):
    baseline = shop(tmp_path / "entries")
    snapshot = baseline.snapshot
    events: dict[str, Value] = {"accepted": creation(snapshot)}
    combined = extend_history(snapshot.history, resealed(events), {})
    preview = preview_batch(snapshot, create_member(), preview_only=True, creation_history=combined)
    assert preview.snapshot is not None, preview.findings
    history = resolve_history(snapshot, preview.snapshot, combined)
    authority = replace(snapshot, history=history.reviewed(snapshot.entries).reviewed(preview.snapshot.entries))
    projected = []
    original = protection.option_snapshot

    def observe(*args, **kwargs):
        result = original(*args, **kwargs)
        projected.append(result)
        return result

    monkeypatch.setattr(protection, "option_snapshot", observe)
    protection.validate_import_application(snapshot, snapshot, authority, events)
    assert projected
    assert all(item.entries[FRESH].text("area") == "work" for item in projected)


def test_direct_link_checks_receive_incoming_creation_history(tmp_path, monkeypatch):
    baseline = shop(tmp_path / "entries")
    any_yaml.replace(
        tmp_path / "entries" / "decision/policy.yml",
        {
            **record_data(baseline.snapshot.entries["decision/policy"]),
            "options": [{"id": "choose", "sets": {FRESH: CREATED}, "delegates": {"targets": [FRESH], "when": {"text": "Small."}}}],
        },
    )
    baseline = read_baseline(tmp_path / "entries")
    history = extend_history(baseline.snapshot.history, resealed({"accepted": creation(baseline.snapshot)}), {})
    projected = []
    original = links.option_snapshot

    def observe(*args, **kwargs):
        result = original(*args, **kwargs)
        if FRESH in result.entries:
            projected.append(result)
        return result

    monkeypatch.setattr(links, "option_snapshot", observe)
    result = preview_batch(baseline.snapshot, create_member(), preview_only=True, creation_history=history)
    assert result.snapshot is not None, result.findings
    assert projected
    assert all(not item.errors for item in projected), [item.errors for item in projected]


def test_new_answer_can_add_an_unprescribed_field_without_replacing_created_meaning(tmp_path):
    root = tmp_path / "entries"
    saved_creation(root)
    after = describe(root)
    assert record_data(load(root).entries[FRESH]) == after


def describe(root):
    any_yaml.replace(
        root / "decision/other.yml",
        {
            "kind": "decision",
            "id": "other",
            "area": "work",
            "because": ["pain/need"],
            "options": [{"id": "describe", "sets": {FRESH: {"says": "A reviewed description."}}}],
        },
    )
    baseline = read_baseline(root)
    event = account(baseline.snapshot, decision="decision/other", chose="describe", include_duration=False)
    before = record_data(baseline.snapshot.entries[FRESH])
    after = {**before, "says": "A reviewed description."}
    ref = fingerprint(after)
    event["before"] = {**cast("dict[str, Value]", event["before"]), FRESH: fingerprint(before)}
    event["after"] = {**cast("dict[str, Value]", event["after"]), FRESH: ref}
    event = event_bases(baseline.snapshot, event)
    result = save(root, baseline, {"members": [], "inspection": {}}, events={"description": event}, content={ref: after})
    assert result.can_save, result.findings

    return after
