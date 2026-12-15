"""A switch cannot share a target with another effective answer of the same batch (ogy-xeuj6)."""

import pytest
from tests.test_v3_answers import files
from tests.test_v3_receipts import persist_snapshot
from tests.test_v3_switches import LAYOUTS, choose

from ogy.v3.answers import answer_batch
from ogy.v3.model import Record, Value
from ogy.v3.review_cards import review_cards
from ogy.v3.snapshot import Snapshot, load

HOLD = "parameter/hold"


def world() -> Snapshot:
    snapshot = Snapshot()
    snapshot.add(Record({"kind": "area", "id": "shop", "area": "shop", "says": "Shop."}))
    snapshot.add(Record({"kind": "parameter", "id": "hold", "area": "shop", "value": 5, "unit": "days"}))
    options: dict[str, Value] = {
        "policy": [{"id": "clear", "sets": {HOLD: {"value": None}}}, {"id": "weeks", "sets": {HOLD: {"unit": "weeks"}}}, {"id": "omit"}],
        "other": [{"id": "six", "sets": {HOLD: {"value": 6}}}, {"id": "omit"}],
        "apart": [{"id": "yes", "sets": {"parameter/lead": {"value": 2}}}, {"id": "omit"}],
    }
    for name, items in options.items():
        snapshot.add(Record({"kind": "decision", "id": name, "area": "shop", "options": items}))
    snapshot.add(Record({"kind": "parameter", "id": "lead", "area": "shop", "value": 1, "unit": "days"}))
    return snapshot


def batch(root, *choices):
    decisions = [f"decision/{name}" for name, _ in choices]
    display = review_cards(load(root), decisions)
    items: Value = [{"decision": f"decision/{name}", "option": option} for name, option in choices]
    return answer_batch(root, items, display.fingerprint, said="Choose both.", by="owner")


@LAYOUTS
@pytest.mark.parametrize("reverse", [False, True])
def test_a_switch_and_a_first_answer_on_one_target_are_refused_whole(tmp_path, layout, reverse):
    root = tmp_path / layout
    persist_snapshot(root, world())
    assert choose(root, "clear", decision="decision/policy").can_save
    before = files(root)
    choices = [("policy", "weeks"), ("other", "six")]
    result = batch(root, *(choices[::-1] if reverse else choices))
    assert not result.can_save
    assert any("share parameter/hold with a switch" in finding.text for finding in result.findings)
    assert files(root) == before


@LAYOUTS
def test_one_at_a_time_publishes_each_answer_on_the_result_of_the_last(tmp_path, layout):
    root = tmp_path / layout
    persist_snapshot(root, world())
    for decision, option in (("policy", "clear"), ("policy", "weeks"), ("other", "six")):
        result = choose(root, option, decision=f"decision/{decision}")
        assert result.can_save, result.findings
    entry = load(root).entries[HOLD]
    assert (entry.value("value"), entry.value("unit")) == (6, "weeks")


@LAYOUTS
def test_a_switch_with_an_answer_on_another_target_still_publishes_together(tmp_path, layout):
    root = tmp_path / layout
    persist_snapshot(root, world())
    assert choose(root, "clear", decision="decision/policy").can_save
    result = batch(root, ("policy", "weeks"), ("apart", "yes"))
    assert result.can_save, result.findings
    snapshot = load(root)
    assert snapshot.entries[HOLD].value("unit") == "weeks"
    assert snapshot.entries["parameter/lead"].value("value") == 2
