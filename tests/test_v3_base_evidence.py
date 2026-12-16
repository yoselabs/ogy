"""Independent changes before the first answer retain evidence (ogy-pxa28)."""

from shutil import copytree

import pytest
from tests.test_v3_mutations import inspected
from tests.test_v3_switches import LAYOUTS, choose
from tests.test_v3_switches_chain import patch
from tests.test_v3_switches_oracle import TARGET, ask
from tests.test_v3_writer import contents

from ogy.v3.answerable import answerable
from ogy.v3.fingerprints import fingerprint
from ogy.v3.history_chain import head
from ogy.v3.history_events import new_event, seal_answer
from ogy.v3.model import Value, record_data
from ogy.v3.snapshot import load
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch


def create(root, entries):
    batch: Value = {
        "members": [{"address": address, "create": fields} for address, fields in entries.items()],
        "inspection": {"absent": list(entries)},
    }
    result = save_batch(root, read_baseline(root, bootstrap=True), batch)
    assert result.can_save, result.findings


def seed(root, start=None, effect=None):
    create(root, {"area/shop": {"area": "shop", "says": "Shop."}})
    if start is not None:
        create(root, {TARGET: {"area": "shop", **start}})
    create(
        root,
        {
            "decision/policy": {
                "area": "shop",
                "options": [{"id": "apply", "sets": {TARGET: effect or {"says": "Chosen."}}}, {"id": "omit"}],
            }
        },
    )


@LAYOUTS
@pytest.mark.parametrize("effect", [{"facts": {"age": {"says": "Age in years."}}}, {"avoid": ["beast"]}])
def test_identical_independent_edit_and_answer_refuse_merged_roots(tmp_path, layout, effect):
    root, session = tmp_path / layout, tmp_path / "session" / layout
    seed(root, {}, effect)
    copytree(root, session)
    assert choose(session, "apply").can_save
    patch(root, TARGET, effect)
    assert record_data(load(root).entries[TARGET]) == record_data(load(session).entries[TARGET])
    assert len(load(root).history.events) == 1
    copytree(session / "history", root / "history", dirs_exist_ok=True)
    before = contents(root)
    assert TARGET in load(root).forks
    assert not load(root).errors
    assert contents(root) == before


@LAYOUTS
@pytest.mark.parametrize("pending_first", [False, True])
def test_pending_observation_and_first_independent_put_are_ordered(tmp_path, layout, pending_first):
    root = tmp_path / layout
    seed(root, {})
    if pending_first:
        assert ask(root, "apply", pending=True).can_save
    patch(root, TARGET, {"avoid": ["beast"]})
    if not pending_first:
        assert ask(root, "apply", pending=True).can_save
    snapshot = load(root)
    assert not snapshot.errors
    assert head(snapshot.history.events, TARGET) is not None
    assert choose(root, "apply").can_save
    assert choose(root, "omit").can_save
    assert load(root).entries[TARGET].value("avoid") == ["beast"]


@LAYOUTS
def test_first_put_follows_earlier_unbased_loss_after_option_is_added(tmp_path, layout):
    root = tmp_path / layout
    seed(root, {"facts": {"old": {"says": "Old."}, "other": {"says": "Other."}}})
    patch(root, "decision/policy", {"options": [{"id": "apply"}, {"id": "omit"}]})
    patch(root, TARGET, {"facts": {"old": None}})
    patch(root, TARGET, {"facts": {"other": None}})
    assert head(load(root).history.events, TARGET) is None
    earlier = set(load(root).history.events)
    assert len(earlier) == 2
    patch(root, "decision/policy", {"options": [{"id": "apply", "sets": {TARGET: {"says": "Chosen."}}}, {"id": "omit"}]})
    assert head(load(root).history.events, TARGET) is None
    patch(root, TARGET, {"avoid": ["beast"]})
    snapshot = load(root)
    current = head(snapshot.history.events, TARGET)
    assert current is not None
    event = snapshot.history.events[current[0]]
    assert {edge.text("event") for edge in event.records("follows")} == earlier


@LAYOUTS
def test_put_before_answer_and_withdrawal_keeps_independent_content(tmp_path, layout):
    root = tmp_path / layout
    seed(root, {})
    patch(root, TARGET, {"avoid": ["beast"]})
    assert choose(root, "apply").can_save
    assert choose(root, "omit").can_save
    assert load(root).entries[TARGET].value("avoid") == ["beast"]


@LAYOUTS
def test_noop_and_unmentioned_target_write_no_evidence(tmp_path, layout):
    root = tmp_path / layout
    seed(root, {"says": "Original."})
    patch(root, TARGET, {"says": "Original."})
    patch(root, "area/shop", {"says": "Updated."})
    assert not load(root).history.events


@LAYOUTS
def test_answer_then_independent_edit_survives_withdrawal(tmp_path, layout):
    root = tmp_path / layout
    seed(root, {})
    assert choose(root, "apply").can_save
    patch(root, TARGET, {"avoid": ["beast"]})
    assert choose(root, "omit").can_save
    assert load(root).entries[TARGET].value("avoid") == ["beast"]


@LAYOUTS
def test_independent_creation_and_compatible_first_answer(tmp_path, layout):
    root = tmp_path / layout
    seed(root, effect={"area": "shop", "says": "Chosen."})
    baseline = read_baseline(root)
    batch: Value = {
        "members": [
            {"address": TARGET, "create": {"area": "shop", "says": "Chosen.", "avoid": ["beast"]}},
            {"address": "decision/policy", "patch": {"options": [{"id": "apply", "sets": {TARGET: {"says": "Chosen."}}}, {"id": "omit"}]}},
        ],
        "inspection": {
            "absent": [TARGET],
            "targets": [{"address": "decision/policy", "seen": fingerprint(record_data(baseline.snapshot.entries["decision/policy"]))}],
        },
    }
    result = save_batch(root, baseline, batch)
    assert result.can_save, result.findings
    assert len(load(root).history.events) == 1
    assert choose(root, "apply").can_save
    assert choose(root, "omit").can_save
    assert load(root).entries[TARGET].value("avoid") == ["beast"]
    assert load(root).entries[TARGET].text("says") == "Chosen."


@LAYOUTS
def test_unresolved_whole_map_fill_makes_every_target_answerable(tmp_path, layout):
    root = tmp_path / layout
    seed(root, {})
    patch(root, "decision/policy", {"options": [{"id": "apply", "sets": {"fill": "changes"}}, {"id": "omit"}]})
    before = set(load(root).history.events)
    patch(root, "area/shop", {"says": "Updated."})
    snapshot = load(root)
    added = snapshot.history.events.keys() - before
    assert len(added) == 1
    event = snapshot.history.events[next(iter(added))]
    assert event.child("base").child("area/shop").text("says") == "Updated."


@LAYOUTS
@pytest.mark.parametrize("operation", ["convert", "loss", "move"])
def test_conversion_and_qualified_loss_start_chains_but_placement_does_not(tmp_path, layout, operation):
    root = tmp_path / layout
    seed(root, {"facts": {"old": {"says": "Old."}}})
    if operation == "move":
        create(root, {"area/work": {"area": "work", "says": "Work."}})
        patch(root, TARGET, {"area": "work"}, operation="move")
        assert head(load(root).history.events, TARGET) is None
        return
    baseline = read_baseline(root)
    fields: Value = {"says": "Converted."} if operation == "convert" else {"facts": {"old": None}}
    batch = inspected(baseline.snapshot, TARGET, "convert" if operation == "convert" else "patch", fields, reason="Independent revision.")
    result = save_batch(root, baseline, batch)
    assert result.can_save, result.findings
    snapshot = load(root)
    current = head(snapshot.history.events, TARGET)
    assert current is not None
    key, base = current
    assert base == record_data(snapshot.entries[TARGET])
    assert snapshot.history.events[key].text("operation") == ("convert" if operation == "convert" else "remove")


@LAYOUTS
@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("remove_option", [False, True])
def test_batch_uses_both_source_and_completed_candidate_for_targets(tmp_path, layout, reverse, remove_option):
    root = tmp_path / layout
    seed(root, {})
    if not remove_option:
        patch(root, "decision/policy", {"options": [{"id": "apply"}, {"id": "omit"}]})
    baseline = read_baseline(root)
    members: list[Value] = [
        {"address": TARGET, "patch": {"avoid": ["beast"]}},
        {
            "address": "decision/policy",
            "patch": {"options": [{"id": "apply", **({} if remove_option else {"sets": {TARGET: {"says": "Chosen."}}})}, {"id": "omit"}]},
        },
    ]
    if reverse:
        members.reverse()
    batch: Value = {
        "members": members,
        "inspection": {
            "targets": [
                {"address": target, "seen": fingerprint(record_data(baseline.snapshot.entries[target]))}
                for target in (TARGET, "decision/policy")
            ]
        },
    }
    result = save_batch(root, baseline, batch)
    assert result.can_save, result.findings
    assert head(load(root).history.events, TARGET) is not None


@LAYOUTS
@pytest.mark.parametrize("forged", [False, True])
def test_imported_put_root_checks_after_image_and_does_not_duplicate_evidence(tmp_path, layout, forged):
    root, session = tmp_path / layout, tmp_path / "session" / layout
    seed(root, {})
    copytree(root, session)
    patch(session, TARGET, {"avoid": ["beast"]})
    remote = load(session)
    key, event = next(iter(remote.history.events.items()))
    data = record_data(event)
    if forged:
        data["base"] = {TARGET: {"says": "Forged."}}
    baseline = read_baseline(root)
    before = contents(root)
    batch = inspected(baseline.snapshot, TARGET, "patch", {"avoid": ["beast"]})
    imported: dict[str, Value] = {key: data}
    retained: dict[str, Value] = {ref: record_data(entry) for ref, entry in remote.history.content.items()}
    result = save_batch(root, baseline, batch, events=imported, content=retained)
    assert result.can_save is not forged, result.findings
    if forged:
        assert any(f"stored independent base differs from event change: {TARGET}" in f.text for f in result.findings)
        assert contents(root) == before
    else:
        assert set(load(root).history.events) == {key}
        result = save_batch(root, read_baseline(root), {"members": [], "inspection": {}}, events=imported, content=retained)
        assert result.can_save, result.findings
        assert set(load(root).history.events) == {key}


@LAYOUTS
def test_legacy_answered_target_is_not_initialized_by_put_or_import(tmp_path, layout):
    root, session = tmp_path / layout, tmp_path / "session" / layout
    seed(root, {})
    copytree(root, session)
    assert choose(session, "apply").can_save
    remote = load(session)
    key, event = next(iter(remote.history.events.items()))
    data = record_data(event)
    data.pop("base")
    data.pop("follows", None)
    baseline = read_baseline(root)
    result = save_batch(
        root,
        baseline,
        inspected(baseline.snapshot, TARGET, "patch", {"says": "Chosen."}),
        events={key: seal_answer(key, data)},
        content={ref: record_data(entry) for ref, entry in remote.history.content.items()},
    )
    assert result.can_save, result.findings
    patch(root, TARGET, {"avoid": ["beast"]})
    assert head(load(root).history.events, TARGET) is None
    before = contents(root)
    result = choose(root, "omit")
    assert not result.can_save
    assert any(TARGET in f.text and "no stored independent base" in f.text for f in result.findings)
    assert contents(root) == before
    baseline = read_baseline(root)
    value = record_data(baseline.snapshot.entries[TARGET])
    ref = fingerprint(value)
    imported, root_event = new_event(
        {
            "operation": "put",
            "where": "unknown",
            "by": "agent",
            "before": {TARGET: ref},
            "after": {TARGET: ref},
            "base": {TARGET: value},
            "follows": [{"event": key, "target": TARGET}],
        }
    )
    result = save_batch(root, baseline, {"members": [], "inspection": {}}, events={imported: record_data(root_event)})
    assert not result.can_save
    assert any(TARGET in f.text and "no stored independent base" in f.text for f in result.findings)
    assert contents(root) == before


@LAYOUTS
def test_a_retained_pending_answer_keeps_its_target_answerable_after_the_option_is_edited(tmp_path, layout):
    effect = {"facts": {"age": {"says": "Age in years."}}}
    root, session = tmp_path / layout, tmp_path / "session" / layout
    seed(root, {}, effect)
    assert ask(root, "apply", pending=True).can_save
    copytree(root, session)
    patch(root, "decision/policy", {"options": [{"id": "apply"}, {"id": "omit"}]})
    patch(root, TARGET, effect)
    puts = [sorted(event.child("after").data) for event in load(root).history.events.values() if event.text("operation") == "put"]
    assert [TARGET] in puts, puts  # the retained pending answer names the target: the put leaves evidence
    assert choose(session, "apply").can_save
    copytree(session / "history", root / "history", dirs_exist_ok=True)
    before = contents(root)
    assert TARGET in load(root).forks
    assert not load(root).errors
    assert contents(root) == before


@LAYOUTS
def test_a_decision_is_evidence_like_any_entry_and_a_whole_map_fill_covers_it(tmp_path, layout):
    root = tmp_path / layout
    seed(root, {}, {"facts": {"age": {"says": "Age."}}})
    create(root, {"decision/other": {"area": "shop", "says": "Original.", "options": [{"id": "keep"}, {"id": "drop"}]}})
    create(
        root, {"decision/third": {"area": "shop", "options": [{"id": "x", "sets": {"decision/other": {"says": "Edited."}}}, {"id": "y"}]}}
    )
    assert "decision/other" in (answerable(load(root)) or set())
    patch(root, "decision/third", {"options": [{"id": "x", "sets": {"fill": "changes"}}, {"id": "y"}]})
    assert answerable(load(root)) is None
    before = set(load(root).history.events)
    patch(root, "decision/other", {"says": "Changed."})
    assert len(load(root).history.events.keys() - before) == 1


@LAYOUTS
def test_two_answers_of_one_decision_fork_even_when_only_one_carries_a_base(tmp_path, layout):
    root, session = tmp_path / layout, tmp_path / "session" / layout
    seed(root, {})
    create(root, {"decision/other": {"area": "shop", "says": "Original.", "options": [{"id": "keep"}, {"id": "drop"}]}})
    patch(root, "decision/policy", {"options": [{"id": "apply", "sets": {"decision/other": {"says": "Edited."}}}, {"id": "omit"}]})
    copytree(root, session)
    assert ask(session, "other:keep", pending=False).can_save
    patch(root, "decision/other", {"says": "Changed."})
    assert ask(root, "other:drop", pending=False).can_save
    copytree(session / "history", root / "history", dirs_exist_ok=True)
    merged = load(root)
    assert not merged.errors, merged.errors
    assert "decision/other" in merged.forks


@LAYOUTS
def test_identical_edits_to_a_prescribed_decision_refuse_merged_roots_instead_of_vanishing(tmp_path, layout):
    root, session = tmp_path / layout, tmp_path / "session" / layout
    seed(root, {})
    create(root, {"decision/other": {"area": "shop", "says": "Original.", "options": [{"id": "keep"}, {"id": "drop"}]}})
    patch(root, "decision/policy", {"options": [{"id": "apply", "sets": {"decision/other": {"says": "Edited."}}}, {"id": "omit"}]})
    copytree(root, session)
    patch(root, "decision/other", {"says": "Edited."})
    assert choose(session, "apply").can_save
    copytree(session / "history", root / "history", dirs_exist_ok=True)
    assert "decision/other" in load(root).forks


@LAYOUTS
def test_a_pending_observation_and_an_independent_put_merge_without_a_fork(tmp_path, layout):
    effect = {"facts": {"age": {"says": "Age."}}}
    root, session = tmp_path / layout, tmp_path / "session" / layout
    seed(root, {}, effect)
    copytree(root, session)
    assert ask(session, "policy:apply", pending=True).can_save
    patch(root, TARGET, {"says": "Independent."})
    copytree(session / "history", root / "history", dirs_exist_ok=True)
    merged = load(root)
    assert not merged.errors, merged.errors
    assert not merged.forks
    assert merged.entries[TARGET].text("says") == "Independent."


@LAYOUTS
def test_an_answer_and_an_independent_edit_of_its_own_decision_merge_without_a_fork(tmp_path, layout):
    root, session = tmp_path / layout, tmp_path / "session" / layout
    seed(root, {})
    create(root, {"decision/other": {"area": "shop", "says": "Original.", "options": [{"id": "keep"}, {"id": "drop"}]}})
    patch(root, "decision/policy", {"options": [{"id": "apply", "sets": {"decision/other": {"says": "Edited."}}}, {"id": "omit"}]})
    copytree(root, session)
    assert ask(session, "other:keep", pending=False).can_save
    patch(root, "decision/other", {"says": "Changed."})
    copytree(session / "history", root / "history", dirs_exist_ok=True)
    merged = load(root)
    assert not merged.errors, merged.errors
    assert "decision/other" not in merged.forks
    assert merged.entries["decision/other"].text("says") == "Changed."
