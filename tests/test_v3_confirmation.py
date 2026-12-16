"""An owner's same-option answer is a confirmation (ogy-zicm4): no content change, pending stays, edits are not hidden."""

import pytest
from tests.test_v3_answers import files
from tests.test_v3_mutations import inspected
from tests.test_v3_receipts import persist_snapshot, shop
from tests.test_v3_switches import LAYOUTS, choose

from ogy.v3.assignments import effective_answers
from ogy.v3.model import record_data
from ogy.v3.snapshot import load
from ogy.v3.storage import read_baseline
from ogy.v3.transitions import confirmation
from ogy.v3.writer import save_batch


def content(root, skip="decision/policy"):
    return {address: record_data(entry) for address, entry in load(root).entries.items() if address != skip}


@LAYOUTS
def test_owner_confirmation_changes_no_content_and_keeps_the_chain_switchable(tmp_path, layout):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    assert choose(root, "five").can_save
    assert choose(root, "three").can_save
    assert choose(root, "five").can_save
    before = content(root)
    again = choose(root, "five")
    assert again.can_save, again.findings
    assert content(root) == before
    assert [a.option.text("id") for a in effective_answers(load(root))] == ["five"]
    assert choose(root, "three").can_save
    assert choose(root, "five").can_save


@LAYOUTS
def test_confirming_an_option_edited_since_it_was_answered_is_refused_without_writing(tmp_path, layout):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    assert choose(root, "three").can_save
    baseline = read_baseline(root)
    edit = inspected(baseline.snapshot, "decision/policy", "patch", {"options": [{"id": "five"}, {"id": "three", "sets": {}}]})
    assert save_batch(root, baseline, edit).can_save
    before = files(root)
    result = choose(root, "three")
    assert not result.can_save
    assert any("option changed since it was answered" in f.text for f in result.findings)
    assert files(root) == before


@LAYOUTS
def test_confirming_an_option_that_prescribes_its_own_decision_is_refused_without_writing(tmp_path, layout):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    baseline = read_baseline(root)
    edit = inspected(
        baseline.snapshot,
        "decision/policy",
        "patch",
        {"options": [{"id": "five"}, {"id": "three", "sets": {"decision/policy": {"says": "Own."}}}]},
    )
    assert save_batch(root, baseline, edit).can_save
    assert choose(root, "three").can_save
    before = files(root)
    result = choose(root, "three")
    assert not result.can_save
    assert any("option prescribes its own decision" in f.text for f in result.findings)
    assert files(root) == before


@pytest.mark.parametrize(("prescribed", "live"), [(3, 3.0), (1, True), (0, False), (1.0, True), (3, "3")])
@LAYOUTS
def test_confirmation_sees_a_live_value_of_another_type_as_changed(tmp_path, layout, prescribed, live):
    """ogy-yaehv: 3 and 3.0, or 1 and True, are different content, so the live copy is not what the option sets."""
    root = tmp_path / layout
    snapshot = shop()
    snapshot.entries["decision/policy"].write("options", [{"id": "five", "sets": {"parameter/hold": {"value": prescribed}}}])
    persist_snapshot(root, snapshot)
    assert choose(root, "five").can_save
    loaded = load(root)
    loaded.entries["parameter/hold"].write("value", live)
    decision = loaded.entries["decision/policy"]
    option = decision.options()[0]
    with pytest.raises(ValueError, match="option changed since it was answered"):
        confirmation(loaded, "decision/policy", option, effective_answers(loaded)[0])
