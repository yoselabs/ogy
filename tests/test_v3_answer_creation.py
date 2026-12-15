"""ogy-6eq0 / C19: placement is a fact of the creating answer event; replay omits area and move owns it afterwards."""

from dataclasses import fields
from typing import cast

import any_yaml
import pytest
from tests.test_v3_history_review import account, seed
from tests.test_v3_mutations import inspected

from ogy.v3.assignments import effective_snapshot
from ogy.v3.checks import check
from ogy.v3.fingerprints import fingerprint
from ogy.v3.model import Value, record_data
from ogy.v3.review_cards import review_cards
from ogy.v3.review_display import build_receipt
from ogy.v3.snapshot import Snapshot, load
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch

CREATED: dict[str, Value] = {"area": "work", "value": 7, "unit": "days", "because": ["pain/need"]}
FRESH = "parameter/fresh"
LAYOUTS = pytest.mark.parametrize("layout", ["entries", "facts"])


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
    return event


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
    result = save_batch(root, baseline, create_member(), events={"accepted": creation(baseline.snapshot, **kwargs)})
    assert result.can_save, result.findings
    return load(root)


def r1(snapshot):
    return [finding for finding in check(snapshot) if finding.check == "R1"]


@LAYOUTS
def test_1_effective_create_with_area_saves_reloads_clean(tmp_path, layout):
    loaded = saved_creation(tmp_path / layout)
    assert not loaded.errors
    assert record_data(loaded.entries[FRESH]) == {"kind": "parameter", "id": "fresh", **CREATED}
    assert not r1(loaded)


@LAYOUTS
def test_2_pending_answer_without_member_keeps_the_entry_absent_and_a_pending_create_is_refused(tmp_path, layout):
    root = tmp_path / layout
    baseline = shop(root)
    pending = creation(baseline.snapshot, pending=True)
    refused = save_batch(root, baseline, create_member(), events={"accepted": pending})
    assert not refused.can_save
    event = account(baseline.snapshot, chose="choose", pending=True, include_duration=False)
    event["before"] = {**cast("dict[str, Value]", event["before"]), FRESH: None}
    event["after"] = {**cast("dict[str, Value]", event["after"]), FRESH: None}
    kept = save_batch(root, baseline, {"members": [], "inspection": {}}, events={"waiting": event})
    assert kept.can_save, kept.findings
    assert FRESH not in load(root).entries


@LAYOUTS
def test_3_move_afterwards_keeps_live_and_effective_area_in_agreement(tmp_path, layout):
    root = tmp_path / layout
    saved_creation(root)
    baseline = read_baseline(root)
    moved = save_batch(root, baseline, inspected(baseline.snapshot, FRESH, "move", {"area": "shop"}))
    assert moved.can_save, moved.findings
    loaded = load(root)
    assert record_data(loaded.entries[FRESH])["area"] == "shop"
    assert record_data(effective_snapshot(loaded).entries[FRESH])["area"] == "shop"
    assert not r1(loaded)
    assert not [finding for finding in check(loaded) if finding.subject == FRESH]


@LAYOUTS
def test_4_a_label_edit_of_the_creating_option_stays_clean(tmp_path, layout):
    root = tmp_path / layout
    saved_creation(root)
    baseline = read_baseline(root)
    options: Value = [{"id": "choose", "label": "Create it", "sets": {FRESH: CREATED}}]
    edited = save_batch(root, baseline, inspected(baseline.snapshot, "decision/policy", "patch", {"options": options}))
    assert not [finding for finding in edited.findings if finding.check == "R1"]
    assert not r1(load(root))


@LAYOUTS
def test_5_a_fill_on_another_field_passes_creation_and_move(tmp_path, layout):
    root = tmp_path / layout
    filled: dict[str, Value] = {**CREATED, "value": {"fill": "amount"}}
    baseline = shop(root, sets={FRESH: filled})
    entry = {**CREATED, "value": 7}
    event = creation(baseline.snapshot, entry=entry, fills={"amount": 7})
    created = save_batch(root, baseline, create_member(entry), events={"accepted": event})
    assert created.can_save, created.findings
    after = read_baseline(root)
    moved = save_batch(root, after, inspected(after.snapshot, FRESH, "move", {"area": "shop"}))
    assert moved.can_save, moved.findings
    assert not r1(load(root))


@LAYOUTS
def test_6_the_identical_option_on_a_second_decision_is_refused(tmp_path, layout):
    root = tmp_path / layout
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


@LAYOUTS
def test_7_two_imported_creations_of_one_target_are_refused_by_name(tmp_path, layout):
    root = tmp_path / layout
    baseline = shop(root)
    first = creation(baseline.snapshot)
    second = {**first, "at": "2026-12-14T13:00:00+00:00"}
    result = save_batch(root, baseline, create_member(), events={"first": first, "second": second})
    assert not result.can_save
    assert any(FRESH in finding.text for finding in result.findings), result.findings


@LAYOUTS
def test_8_a_value_patch_of_the_created_entry_is_refused_as_on_an_ordinary_answer_target(tmp_path, layout):
    root = tmp_path / layout
    saved_creation(root)
    baseline = read_baseline(root)
    patched = save_batch(root, baseline, inspected(baseline.snapshot, FRESH, "patch", {"value": 9}))
    other = tmp_path / f"{layout}-ordinary"
    seed(other)
    plain = read_baseline(other)
    event = account(plain.snapshot)
    assert save_batch(other, plain, {"members": [], "inspection": {}}, events={"accepted": event}).can_save
    after = read_baseline(other)
    ordinary = save_batch(other, after, inspected(after.snapshot, "parameter/duration", "patch", {"value": 9}))
    assert patched.can_save is ordinary.can_save


def test_10_the_snapshot_gains_no_field_for_placement():
    assert sorted(field.name for field in fields(Snapshot)) == [
        "allocated_ids",
        "answer_source",
        "answers",
        "approval_claims",
        "context",
        "effective_view",
        "entries",
        "errors",
        "history",
        "hypothetical",
        "observed_files",
        "repository",
        "reserved_ids",
        "reserved_parts",
        "selection_origins",
        "subjects",
    ]
