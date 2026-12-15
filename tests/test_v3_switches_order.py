"""Equal fingerprints cannot order events backwards into a lost edit (ogy-zl2fy, Astra round 2)."""

from datetime import UTC, datetime
from typing import override

import pytest
from tests.test_v3_mutations import inspected
from tests.test_v3_receipts import persist_snapshot
from tests.test_v3_switches import LAYOUTS, choose

from ogy.v3 import history_events
from ogy.v3.model import Record, Value
from ogy.v3.snapshot import Snapshot, load
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch


def world() -> Snapshot:
    snapshot = Snapshot()
    snapshot.add(Record({"kind": "area", "id": "shop", "area": "shop", "says": "Shop."}))
    for name in ("left", "right"):
        snapshot.add(Record({"kind": "parameter", "id": name, "area": "shop", "value": 1, "unit": "days"}))
    options: dict[str, Value] = {
        "policy": [
            {"id": "first", "sets": {"parameter/left": {"value": 2}}},
            {"id": "next", "sets": {"parameter/right": {"value": 2}}},
            {"id": "omit"},
        ],
        "other": [
            {"id": "clear", "sets": {"parameter/left": {"says": None}}},
            {"id": "release", "sets": {"parameter/right": {"says": "other"}}},
            {"id": "omit"},
        ],
    }
    for name, items in options.items():
        snapshot.add(Record({"kind": "decision", "id": name, "area": "shop", "options": items}))
    return snapshot


def put(root, address: str, fields: Value) -> None:
    baseline = read_baseline(root)
    assert save_batch(root, baseline, inspected(baseline.snapshot, address, "patch", fields)).can_save


class FixedClock(datetime):
    @classmethod
    @override
    def now(cls, tz=None):
        return cls(2026, 12, 14, 12, tzinfo=UTC)


def withdraw_after_clear(root) -> tuple[bool, Value]:
    steps = [
        lambda: choose(root, "first", decision="decision/policy"),
        lambda: put(root, "parameter/left", {"says": "abc"}),
        lambda: choose(root, "next", decision="decision/policy"),
        lambda: put(root, "parameter/left", {"says": "def"}),
        lambda: choose(root, "clear", decision="decision/other"),
    ]
    for step in steps:
        outcome = step()
        assert outcome is None or outcome.can_save, outcome.findings
    result = choose(root, "release", decision="decision/other")
    return result.can_save, load(root).entries["parameter/left"].value("says")


@pytest.mark.xfail(strict=True, reason="ogy-lmh64: equal recorded instants let fingerprint inference order events backwards")
@LAYOUTS
def test_equal_recorded_instants_never_lose_an_independent_edit(tmp_path, layout, monkeypatch):
    monkeypatch.setattr(history_events, "datetime", FixedClock)
    root = tmp_path / layout
    persist_snapshot(root, world())
    saved, says = withdraw_after_clear(root)
    assert not saved or says == "def", says


@LAYOUTS
def test_an_edit_made_before_a_later_clear_is_never_lost_by_withdrawing_it(tmp_path, layout):
    """Fingerprints alone place `clear` before `first`; the recorded instants disagree, so the withdrawal refuses or keeps `def`."""
    root = tmp_path / layout
    persist_snapshot(root, world())
    steps = [
        lambda: choose(root, "first", decision="decision/policy"),
        lambda: put(root, "parameter/left", {"says": "abc"}),
        lambda: choose(root, "next", decision="decision/policy"),
        lambda: put(root, "parameter/left", {"says": "def"}),
        lambda: choose(root, "clear", decision="decision/other"),
    ]
    for step in steps:
        outcome = step()
        assert outcome is None or outcome.can_save, outcome.findings
    result = choose(root, "release", decision="decision/other")
    entry = load(root).entries["parameter/left"]
    assert not result.can_save or entry.value("says") == "def", entry.value("says")
