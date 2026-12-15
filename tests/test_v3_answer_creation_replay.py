"""C19 review: replay preserves live content and preview agrees with publication."""

from typing import cast

import any_yaml
import pytest
from tests.test_v3_answer_creation import CREATED, FRESH, LAYOUTS, create_member, creation, resealed, save, saved_creation, shop
from tests.test_v3_history_review import account, seed
from tests.test_v3_mutations import inspected
from tests.test_v3_writer import contents
from tests.v3_records import write_answer

from ogy.v3.bases import event_bases
from ogy.v3.checks import check
from ogy.v3.cli import run
from ogy.v3.fingerprints import fingerprint
from ogy.v3.history import History, extend_history
from ogy.v3.model import Value, record_data
from ogy.v3.snapshot import load
from ogy.v3.storage import read_baseline
from ogy.v3.transactions import preview_batch


@LAYOUTS
def test_creation_history_checks_do_not_leak_between_alternating_views(tmp_path, layout):
    snapshot = saved_creation(tmp_path / layout)
    # The live entry already exists: only its creating event permits replay to omit placement.
    with snapshot.trusted_index() as indexed:
        verdicts = [
            any(finding.check == "R1" for finding in check(indexed, creation_history=history))
            for history in (None, History(), None, History())
        ]
    assert verdicts == [False, True, False, True]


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


@LAYOUTS
def test_later_answer_description_is_never_restored_over_live_edit(tmp_path, layout):
    root = tmp_path / layout
    saved_creation(root)
    describe(root)
    baseline = read_baseline(root)
    assert save(root, baseline, inspected(baseline.snapshot, FRESH, "move", {"area": "shop"})).can_save
    live = {**record_data(load(root).entries[FRESH]), "says": "Live description."}
    any_yaml.replace(root / "parameter/fresh.yml", live)
    baseline = read_baseline(root)
    before = contents(root)
    result = save(root, baseline, inspected(baseline.snapshot, "area/work", "patch", {"says": "Updated work."}))
    assert not result.can_save, result.findings
    assert contents(root) == before
    assert load(root).entries[FRESH].text("says") == "Live description."


@LAYOUTS
def test_replay_never_treats_a_live_revert_as_initial_application(tmp_path, layout):
    root = tmp_path / layout
    saved_creation(root)
    describe(root)
    live = record_data(load(root).entries[FRESH])
    any_yaml.replace(root / f"history/content/{fingerprint(live)}.yml", live)
    live.pop("says")
    any_yaml.replace(root / "parameter/fresh.yml", live)
    baseline = read_baseline(root)
    before = contents(root)
    result = save(root, baseline, inspected(baseline.snapshot, "area/work", "patch", {"says": "Updated work."}))
    assert not result.can_save, result.findings
    assert contents(root) == before


@LAYOUTS
@pytest.mark.parametrize("creates", [False, True])
def test_replay_never_restores_existing_target_of_answer_over_live_edit(tmp_path, layout, creates):
    root = tmp_path / layout
    batch: Value
    if creates:
        baseline = shop(root, sets={FRESH: CREATED, "parameter/duration": {"value": 5}})
        event = creation(baseline.snapshot)
        before = record_data(baseline.snapshot.entries["parameter/duration"])
        event["before"] = {**cast("dict[str, Value]", event["before"]), "parameter/duration": fingerprint(before)}
        event["after"] = {**cast("dict[str, Value]", event["after"]), "parameter/duration": fingerprint({**before, "value": 5})}
        batch = create_member()
    else:
        seed(root)
        baseline = read_baseline(root)
        event = account(baseline.snapshot)
        batch = {"members": [], "inspection": {}}
    assert save(root, baseline, batch, events={"accepted": event}).can_save
    reviewed = record_data(load(root).entries["parameter/duration"])
    any_yaml.replace(root / f"history/content/{fingerprint(reviewed)}.yml", reviewed)
    live = {**reviewed, "value": 9}
    any_yaml.replace(root / "parameter/duration.yml", live)
    baseline = read_baseline(root)
    before = contents(root)
    result = save(root, baseline, inspected(baseline.snapshot, "area/work", "patch", {"says": "Updated work."}))
    assert not result.can_save, result.findings
    assert contents(root) == before
    assert load(root).entries["parameter/duration"].value("value") == 9


@LAYOUTS
def test_authored_initial_placement_must_match_recorded_creation(tmp_path, layout):
    root = tmp_path / layout
    baseline = shop(root)
    recorded = {"kind": "parameter", "id": "fresh", **CREATED}
    before = contents(root)
    result = save(
        root,
        baseline,
        create_member({**CREATED, "area": "shop"}),
        events={"accepted": creation(baseline.snapshot)},
        content={fingerprint(recorded): recorded},
    )
    assert not result.can_save, result.findings
    assert any(FRESH in finding.text or FRESH in finding.addresses for finding in result.findings)
    assert contents(root) == before


@LAYOUTS
def test_preview_refuses_second_answer_placement_like_writer(tmp_path, layout):
    root = tmp_path / layout
    saved_creation(root)
    baseline = read_baseline(root)
    event = account(baseline.snapshot, chose="choose", include_duration=False)
    before = record_data(baseline.snapshot.entries[FRESH])
    after = {**before, "says": "An added description."}
    event["before"] = {**cast("dict[str, Value]", event["before"]), FRESH: fingerprint(before)}
    event["after"] = {**cast("dict[str, Value]", event["after"]), FRESH: fingerprint(after)}
    event = event_bases(baseline.snapshot, event)
    batch = inspected(baseline.snapshot, FRESH, "patch", {"says": after["says"]})
    history = extend_history(baseline.snapshot.history, resealed({"second": event}), {fingerprint(after): after})
    preview = preview_batch(baseline.snapshot, batch, preview_only=False, creation_history=history)
    written = save(root, baseline, batch, events={"second": event})
    assert not written.can_save, written.findings
    assert not preview.can_save, preview.findings
    assert any("area cannot be written through sets" in finding.text for finding in preview.findings), preview.findings


@LAYOUTS
def test_preview_refuses_incoming_creation_over_authored_value_like_writer(tmp_path, layout):
    root = tmp_path / layout
    baseline = shop(root)
    event = creation(baseline.snapshot)
    recorded = {"kind": "parameter", "id": "fresh", **CREATED}
    content: dict[str, Value] = {fingerprint(recorded): recorded}
    history = extend_history(baseline.snapshot.history, resealed({"accepted": event}), content)
    batch = create_member({**CREATED, "value": 9})
    preview = preview_batch(baseline.snapshot, batch, preview_only=False, creation_history=history)
    written = save(root, baseline, batch, events={"accepted": event}, content=content)
    assert not written.can_save, written.findings
    assert not preview.can_save, preview.findings


@LAYOUTS
@pytest.mark.parametrize("surface", ["check", "cli"])
def test_superseding_duplicate_creation_reports_integrity_finding(tmp_path, capsys, layout, surface):
    root = tmp_path / layout
    loaded = saved_creation(root)
    first = record_data(loaded.history.events["accepted"])
    second = resealed(
        {
            "second": {
                **first,
                "at": "2026-12-14T13:00:00+00:00",
                "follows": [{"event": "accepted", "target": FRESH}],
                "supersedes": [{"event": "accepted", "target": FRESH, "fields": [["value"]]}],
            }
        }
    )["second"]
    any_yaml.replace(root / "history/events/second.yml", second)
    snapshot = load(root)
    assert not snapshot.errors
    if surface == "check":
        findings = check(snapshot)
        assert any(f.check == "R1" and FRESH in f.addresses and "two answers" in f.text for f in findings), findings
    else:
        assert run(["check", str(root)]) == 3
        output = capsys.readouterr().out
        assert "R1" in output and FRESH in output and "two answers" in output


@LAYOUTS
@pytest.mark.parametrize("conversion", [False, True])
def test_ordinary_live_revert_is_not_a_first_application(tmp_path, layout, conversion):
    root = tmp_path / layout
    seed(root)
    baseline = read_baseline(root)
    original = record_data(baseline.snapshot.entries["parameter/duration"])
    event = account(baseline.snapshot, chose="three")
    result = {**original, "value": 3}
    event["after"] = {**cast("dict[str, Value]", event["after"]), "parameter/duration": fingerprint(result)}
    assert save(
        root, baseline, {"members": [], "inspection": {}}, events={"accepted": event}, content={fingerprint(result): result}
    ).can_save
    baseline = read_baseline(root)
    batch = inspected(baseline.snapshot, "parameter/duration", "convert" if conversion else "patch", {"says": "Described."})
    if conversion:
        assert isinstance(batch, dict) and isinstance(batch["members"], list)
        member = batch["members"][0]
        assert isinstance(member, dict)
        member["reason"] = "Describe the duration."
    assert save(root, baseline, batch).can_save
    if conversion:
        converted = record_data(load(root).entries["parameter/duration"])
        any_yaml.replace(root / f"history/content/{fingerprint(converted)}.yml", converted)
    any_yaml.replace(root / "parameter/duration.yml", original)
    baseline = read_baseline(root)
    assert not baseline.snapshot.errors
    before = contents(root)
    saved = save(root, baseline, inspected(baseline.snapshot, "area/work", "patch", {"says": "Updated."}))
    assert not saved.can_save, saved.findings
    assert contents(root) == before
    assert load(root).entries["parameter/duration"].value("value") == 5


@LAYOUTS
def test_retained_creation_cannot_be_recreated_in_another_area(tmp_path, layout):
    root = tmp_path / layout
    saved_creation(root)
    baseline = read_baseline(root)
    assert save(root, baseline, inspected(baseline.snapshot, FRESH, "patch", {"says": "Described."})).can_save
    (root / "parameter/fresh.yml").unlink()
    baseline = read_baseline(root)
    before = contents(root)
    batch: Value = {"members": [{"address": FRESH, "create": {**CREATED, "area": "shop"}}], "inspection": {"absent": [FRESH]}}
    for history in (None, baseline.snapshot.history):
        preview = preview_batch(baseline.snapshot, batch, preview_only=False, creation_history=history)
        assert not preview.can_save, preview.findings
    assert not save(root, baseline, batch).can_save
    assert contents(root) == before


@LAYOUTS
def test_imported_creation_cannot_replace_existing_live_entry_in_preview(tmp_path, layout):
    root = tmp_path / layout
    baseline = shop(root)
    event = creation(baseline.snapshot)
    recorded = {"kind": "parameter", "id": "fresh", **CREATED}
    any_yaml.replace(root / "parameter/fresh.yml", {**recorded, "value": 9})
    baseline = read_baseline(root)
    content: dict[str, Value] = {fingerprint(recorded): recorded}
    history = extend_history(baseline.snapshot.history, resealed({"accepted": event}), content)
    batch: Value = {"members": [], "inspection": {}}
    before = contents(root)
    preview = preview_batch(baseline.snapshot, batch, preview_only=False, creation_history=history)
    saved = save(root, baseline, batch, events={"accepted": event}, content=content)
    assert not saved.can_save, saved.findings
    assert not preview.can_save, preview.findings
    assert any("outside its recorded transition" in f.text for f in preview.findings)
    assert contents(root) == before


@LAYOUTS
def test_readiness_reports_duplicate_creation_without_raising(tmp_path, capsys, layout):
    root = tmp_path / layout
    loaded = saved_creation(root)
    first = record_data(loaded.history.events["accepted"])
    second = resealed(
        {
            "second": {
                **first,
                "at": "2026-12-14T13:00:00+00:00",
                "follows": [{"event": "accepted", "target": FRESH}],
                "supersedes": [{"event": "accepted", "target": FRESH, "fields": [["value"]]}],
            }
        }
    )["second"]
    any_yaml.replace(root / "history/events/second.yml", second)
    assert run(["check", str(root), "--ready", "flow/order"]) == 3
    output = capsys.readouterr().out
    assert "R1" in output and FRESH in output and "two answers" in output


@LAYOUTS
def test_unrelated_creation_does_not_block_first_step_application(tmp_path, layout):
    root = tmp_path / layout
    saved_creation(root)
    any_yaml.replace(root / "flow/f.yml", {"kind": "flow", "id": "f", "area": "work"})
    any_yaml.replace(
        root / "decision/steps.yml",
        {
            "kind": "decision",
            "id": "steps",
            "area": "work",
            "because": ["pain/need"],
            "options": [{"id": "keep", "sets": {"flow/f": {"steps": [{"id": "work", "does": "Work."}]}}}],
        },
    )
    write_answer(root, "decision/steps", "keep", identity="steps")
    baseline = read_baseline(root)
    batch = inspected(baseline.snapshot, "area/work", "patch", {"says": "Updated."})
    preview = preview_batch(baseline.snapshot, batch)
    saved = save(root, baseline, batch)
    assert preview.can_save, preview.findings
    assert saved.can_save, saved.findings
    assert load(root).entries["flow/f"].records("steps")[0].text("id") == "work"
