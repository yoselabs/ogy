"""Moves and durable losses through ordinary inspected put batches (ogy-112p)."""

from pathlib import Path
from typing import cast

import any_yaml
import pytest
from tests.snapshot_templates import copy_template
from tests.test_v3_writer import contents, creates
from tests.v3_records import write_answer

from ogy.v3 import snapshot as reader
from ogy.v3 import writer
from ogy.v3.cli import run
from ogy.v3.inspections import fingerprint
from ogy.v3.model import Value, record_data
from ogy.v3.snapshot import Snapshot, load
from ogy.v3.storage import read_baseline
from ogy.v3.transactions import preview_batch
from ogy.v3.writer import save_batch


def inspected(snapshot: Snapshot, address: str, operation: str, fields: Value, **extra: Value) -> Value:
    return {
        "members": [{"address": address, operation: fields, **extra}],
        "inspection": {"targets": [{"address": address, "seen": fingerprint(record_data(snapshot.entries[address]))}]},
    }


def seed(root: Path) -> None:
    copy_template(root, build_seed)


def build_seed(root: Path, _variant: str) -> None:
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    any_yaml.replace(root / "area/shop.yml", {"id": "shop", "kind": "area", "area": "shop", "says": "Shop."})


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("reason", [None, "", "   ", "\t\n", "  A supplied reason.  "])
def test_optional_loss_reason_has_identical_preview_and_save_rules(tmp_path, layout, reason):
    root = tmp_path / layout
    seed(root)
    any_yaml.replace(root / "term/animal.yml", {"kind": "term", "id": "animal", "area": "work", "facts": {"old": {"says": "Old."}}})
    baseline = read_baseline(root)
    batch = inspected(
        baseline.snapshot, "term/animal", "patch", {"facts": {"old": None}}, **({"reason": reason} if reason is not None else {})
    )
    preview = preview_batch(baseline.snapshot, batch)
    assert preview.can_save
    saved = save_batch(root, baseline, batch)
    assert saved.can_save, saved.findings
    event = next(iter(load(root).history.events.values()))
    assert event.text("reason") == (reason.strip() if reason and reason.strip() else "unknown")


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("reverse", [False, True])
def test_mixed_batch_move_refusal_names_the_responsible_member(tmp_path, layout, reverse):
    root = tmp_path / layout
    seed(root)
    any_yaml.replace(root / "term/t.yml", {"kind": "term", "id": "t", "area": "work"})
    any_yaml.replace(
        root / "decision/policy.yml",
        {"kind": "decision", "id": "policy", "area": "work", "options": [{"id": "three", "sets": {"parameter/duration": {"value": 3}}}]},
    )
    write_answer((root / "decision/policy.yml").parent.parent, "decision/policy", "three")
    baseline = read_baseline(root)
    members: list[Value] = [
        {"address": "parameter/duration", "move": {"area": "shop"}},
        {"address": "term/t", "withdraw": {"reason": "Retire unrelated draft."}},
    ]
    if reverse:
        members.reverse()
    batch: Value = {
        "members": members,
        "inspection": {
            "targets": [
                {"address": address, "seen": fingerprint(record_data(baseline.snapshot.entries[address]))}
                for address in ("parameter/duration", "term/t")
            ]
        },
    }
    original = contents(root)
    preview = preview_batch(baseline.snapshot, batch)
    saved = save_batch(root, baseline, batch)
    assert not preview.can_save and preview.findings == saved.findings
    finding = next(f for f in preview.findings if "move" in f.text and "projection" in f.text)
    assert finding.subject == "parameter/duration"
    assert finding.occurrence == ("batch", 1 if reverse else 0, "area")
    assert contents(root) == original


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("loss", [False, True])
def test_move_refuses_outstanding_projection_without_changing_meaning_or_retiring_parts(tmp_path, layout, loss):
    root = tmp_path / layout
    seed(root)
    target = "term/animal" if loss else "parameter/duration"
    if loss:
        any_yaml.replace(root / "term/animal.yml", {"kind": "term", "id": "animal", "area": "work", "facts": {"old": {"says": "Old."}}})
    patch = {"facts": {"old": None}} if loss else {"value": 3}
    any_yaml.replace(
        root / "decision/policy.yml",
        {"kind": "decision", "id": "policy", "area": "work", "options": [{"id": "selected", "sets": {target: patch}}]},
    )
    write_answer((root / "decision/policy.yml").parent.parent, "decision/policy", "selected")
    baseline = read_baseline(root)
    original = contents(root)
    batch = inspected(baseline.snapshot, target, "move", {"area": "shop"})
    assert preview_batch(baseline.snapshot, batch).snapshot is None
    result = save_batch(root, baseline, batch)
    assert not result.can_save
    if loss:
        assert any(f.check == "R1" and "removed qualified identity" in f.text for f in result.findings)
    else:
        assert any("move" in f.text and "projection" in f.text for f in result.findings)
    assert contents(root) == original


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_preview_and_save_both_refuse_option_reuse_of_a_prospectively_retired_fact(tmp_path, layout):
    root = tmp_path / layout
    seed(root)
    any_yaml.replace(root / "term/animal.yml", {"kind": "term", "id": "animal", "area": "work", "facts": {"old": {"says": "Old."}}})
    any_yaml.replace(
        root / "decision/policy.yml",
        {
            "kind": "decision",
            "id": "policy",
            "area": "work",
            "options": [{"id": "restore", "sets": {"term/animal": {"facts": {"old": {"says": "Again."}}}}}],
        },
    )
    baseline = read_baseline(root)
    batch = inspected(baseline.snapshot, "term/animal", "patch", {"facts": {"old": None}})
    original = contents(root)
    preview = preview_batch(baseline.snapshot, batch)
    saved = save_batch(root, baseline, batch)
    assert preview.snapshot is None and saved.snapshot is None
    assert preview.findings == saved.findings
    assert any(
        f.subject.startswith("decision/policy#options/restore") and "term/animal#facts/old" in f.subject and "removed" in f.text
        for f in preview.findings
    )
    assert contents(root) == original


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_reviewed_loss_outside_batch_members_stays_recoverable_on_unrelated_save(tmp_path, layout):
    root = tmp_path / layout
    seed(root)
    old: dict[str, Value] = {"kind": "term", "id": "animal", "area": "work", "facts": {"old": {"says": "Old."}}}
    any_yaml.replace(root / "term/animal.yml", old)
    any_yaml.replace(
        root / "decision/policy.yml",
        {
            "kind": "decision",
            "id": "policy",
            "area": "work",
            "options": [{"id": "selected", "sets": {"term/animal": {"facts": {"old": None}}}}],
        },
    )
    write_answer((root / "decision/policy.yml").parent.parent, "decision/policy", "selected")
    any_yaml.replace(root / "term/animal.yml", {**old, "facts": {}})
    baseline = read_baseline(root)
    batch = inspected(baseline.snapshot, "area/work", "patch", {"says": "Updated work."})
    preview = preview_batch(baseline.snapshot, batch)
    assert preview.can_save
    result = save_batch(root, baseline, batch)
    assert result.can_save, result.findings
    loaded = load(root)
    assert ("term/animal#facts", "old") in loaded.reserved_parts
    assert loaded.history.resolve("term/animal", fingerprint(old), loaded.entries) == old


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("bad", [[], [{}], False, "bad"])
def test_malformed_event_imports_are_structured_refusals(tmp_path, layout, bad):
    root = tmp_path / layout
    seed(root)
    original = contents(root)
    result = save_batch(root, read_baseline(root), {"members": [], "inspection": {}}, events=bad)
    assert not result.can_save and any("mappings" in f.text for f in result.findings)
    assert contents(root) == original


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("location", ["entry", "ancestor", "new-destination"])
def test_publication_inspection_failure_refuses_before_withdrawal_and_preserves_exact_base(tmp_path, monkeypatch, layout, location):
    root = tmp_path / layout
    seed(root)
    target = root / "parameter/duration.yml"
    target.chmod(0o640)
    baseline = read_baseline(root)
    original = contents(root)
    stat, publish = Path.stat, writer.publish
    active, failed, verifications = False, False, []

    def inspect(path, *args, **kwargs):
        nonlocal failed
        matches = (
            path == target
            if location == "entry"
            else path == root / "history"
            if location == "ancestor"
            else path.is_relative_to(root / "history/events")
        )
        if active and matches and not failed:
            failed = True
            raise OSError(5, "injected publication inspection failure")
        return stat(path, *args, **kwargs)

    def publishing(*args, **kwargs):
        nonlocal active
        active = True
        return publish(*args, **kwargs)

    def verify(*_args, **_kwargs):
        verifications.append(True)
        message = "injected final verification failure"
        raise ValueError(message)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "stat", inspect)
        patch.setattr(writer, "publish", publishing)
        patch.setattr(writer, "reload_candidate", verify)
        result = save_batch(root, baseline, inspected(baseline.snapshot, "parameter/duration", "withdraw", {"reason": "Retire draft."}))
    assert failed and not result.can_save
    assert not verifications
    assert contents(root) == original


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_move_changes_only_placement_and_preserves_inspected_identity(tmp_path, layout):
    root = tmp_path / layout
    seed(root)
    baseline = read_baseline(root)
    before = record_data(baseline.snapshot.entries["parameter/duration"])
    result = save_batch(root, baseline, inspected(baseline.snapshot, "parameter/duration", "move", {"area": "shop"}))
    assert result.can_save
    assert record_data(load(root).entries["parameter/duration"]) == {**before, "area": "shop"}
    assert not list(root.glob("history/events/*.yml"))


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("reason", [None, "", "The draft is no longer needed."])
def test_withdraw_requires_reason_and_retains_recoverable_content(tmp_path, layout, reason):
    root = tmp_path / layout
    seed(root)
    baseline = read_baseline(root)
    before = record_data(baseline.snapshot.entries["parameter/duration"])
    original = contents(root)
    batch = inspected(baseline.snapshot, "parameter/duration", "withdraw", {} if reason is None else {"reason": reason})
    result = save_batch(root, baseline, batch)
    assert result.can_save is bool(reason)
    if not reason:
        assert contents(root) == original
        return
    snapshot = load(root)
    assert "parameter/duration" not in snapshot.entries
    assert "duration" in snapshot.reserved_ids
    assert snapshot.history.resolve("parameter/duration", fingerprint(before), snapshot.entries) == before
    events = list(snapshot.history.events.values())
    assert len(events) == 1 and events[0].text("operation") == "remove" and events[0].text("reason") == reason
    recreate: Value = {
        "members": [{"address": "term/duration", "create": {"area": "shop", "says": "Again."}}],
        "inspection": {"absent": ["term/duration"]},
    }
    assert not save_batch(root, read_baseline(root), recreate).can_save


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_qualified_losses_reserve_keys_after_reload_and_keep_other_parents_valid(tmp_path, layout):
    root = tmp_path / layout
    seed(root)
    before: dict[str, Value] = {"kind": "term", "id": "animal", "area": "work", "facts": {"old": {"says": "A draft fact."}}}
    any_yaml.replace(root / "term/animal.yml", before)
    baseline = read_baseline(root)
    batch = inspected(baseline.snapshot, "term/animal", "patch", {"facts": {"old": None}}, reason="The fact no longer applies.")
    assert save_batch(root, baseline, batch).can_save
    loaded = load(root)
    assert loaded.history.resolve("term/animal", fingerprint(before), loaded.entries) == before
    retired = inspected(loaded, "term/animal", "patch", {"facts": {"old": {"says": "Reused."}}})
    assert not save_batch(root, read_baseline(root), retired).can_save
    other: Value = {
        "members": [{"address": "term/other", "create": {"area": "work", "facts": {"old": {"says": "Independent."}}}}],
        "inspection": {"absent": ["term/other"]},
    }
    assert save_batch(root, read_baseline(root), other).can_save


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("qualified", [False, True])
@pytest.mark.parametrize("loss", ["before-preview", "between-calls"])
def test_missing_committed_removal_is_an_integrity_fault_across_cli_calls(tmp_path, monkeypatch, capsys, *, layout, qualified, loss):
    """Finding 12: HEAD evidence survives neither fresh-preview nor fresh-save amnesia."""

    root = tmp_path / layout
    seed(root)
    data = {"kind": "term", "id": "animal", "area": "work", "facts": {"old": {"says": "Old."}}}
    any_yaml.replace(root / "term/animal.yml", data)
    baseline = read_baseline(root)
    batch = (
        inspected(baseline.snapshot, "term/animal", "patch", {"facts": {"old": None}}, reason="Retired.")
        if qualified
        else inspected(baseline.snapshot, "term/animal", "withdraw", {"reason": "Retired."})
    )
    assert save_batch(root, baseline, batch).can_save
    committed = {p: p.read_bytes() for p in root.glob("history/events/*.yml")}
    monkeypatch.setattr(reader, "head_event_files", lambda *_args: committed)
    current = load(root)
    batch = inspected(current, "parameter/duration", "patch", {"value": 3})
    file = tmp_path / "batch.yml"
    any_yaml.replace(file, batch)
    if loss == "between-calls":
        assert run(["put", str(root), "--file", str(file), "--preview"]) == 0
    for path in committed:
        path.unlink()
    original = contents(root)
    if loss == "before-preview":
        assert run(["put", str(root), "--file", str(file), "--preview"]) == 3
    assert run(["check", str(root)]) == 3
    assert run(["put", str(root), "--file", str(file)]) == 3
    assert contents(root) == original
    assert "HEAD" in capsys.readouterr().out


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_unrelated_additions_do_not_invalidate_committed_reservations(tmp_path, monkeypatch, layout):

    root = tmp_path / layout
    seed(root)
    baseline = read_baseline(root)
    assert save_batch(root, baseline, inspected(baseline.snapshot, "parameter/duration", "withdraw", {"reason": "Retired."})).can_save
    committed = {p: p.read_bytes() for p in root.glob("history/events/*.yml")}
    monkeypatch.setattr(reader, "head_event_files", lambda target, _repo: committed if target == root else {})
    baseline = read_baseline(root)
    any_yaml.replace(root / "term/unrelated.yml", {"kind": "term", "id": "unrelated", "area": "work"})
    result = save_batch(root, baseline, inspected(baseline.snapshot, "area/work", "patch", {"says": "Updated work."}))
    assert result.can_save and result.snapshot is not None and "duration" in result.snapshot.reserved_ids


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("operation,fields", [("withdraw", {"reason": "Retired."}), ("convert", {"value": 3})])
def test_approved_content_cannot_be_withdrawn_or_changed_by_conversion(tmp_path, layout, operation, fields):
    root = tmp_path / layout
    seed(root)
    any_yaml.replace(
        root / "decision/policy.yml",
        {"kind": "decision", "id": "policy", "area": "work", "options": [{"id": "five", "sets": {"parameter/duration": {"value": 5}}}]},
    )
    write_answer((root / "decision/policy.yml").parent.parent, "decision/policy", "five")
    baseline = read_baseline(root)
    original = contents(root)
    extra = {"reason": "Convert draft meaning."} if operation == "convert" else {}
    result = save_batch(root, baseline, inspected(baseline.snapshot, "parameter/duration", operation, fields, **extra))
    assert not result.can_save and any(f.check == "R3" for f in result.findings)
    assert contents(root) == original


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_t1_draft_withdrawal_retains_exact_content_without_changing_the_capture(tmp_path, layout):
    root = tmp_path / layout
    members = cast("Value", any_yaml.load_plain(Path("evals/T1-capture/revised/batch.yml").read_text(encoding="utf-8")))
    assert isinstance(members, list)
    batch: Value = {"members": members, "inspection": {"absent": [m["address"] for m in members if isinstance(m, dict)]}}
    assert save_batch(root, read_baseline(root, bootstrap=True), batch).can_save
    # This original T1 card has no incoming references and no answer.
    address = "decision/late-and-concurrent-results"
    baseline = read_baseline(root)
    before = record_data(baseline.snapshot.entries[address])
    result = save_batch(
        root, baseline, inspected(baseline.snapshot, address, "withdraw", {"reason": "Withdraw this draft correlation policy."})
    )
    assert result.can_save
    loaded = load(root)
    assert len(loaded.entries) == 37
    assert loaded.history.resolve(address, fingerprint(before), loaded.entries) == before


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_loss_preview_displays_reason_and_exact_displaced_values(tmp_path, capsys, layout):
    root = tmp_path / layout
    seed(root)
    baseline = read_baseline(root)
    batch = inspected(baseline.snapshot, "parameter/duration", "withdraw", {"reason": "Retire draft timing."})
    file = tmp_path / "batch.yml"
    any_yaml.replace(file, batch)
    original = contents(root)
    assert run(["put", str(root), "--file", str(file), "--preview"]) == 0
    output = capsys.readouterr().out
    assert "losses:" in output and "value: 5" in output and "Retire draft timing." in output
    assert contents(root) == original


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("existing_history", [False, True])
@pytest.mark.parametrize("operation", ["withdraw", "convert"])
def test_failed_loss_publication_restores_exact_entries_events_content_and_directories(
    tmp_path, monkeypatch, *, layout, existing_history, operation
):
    root = tmp_path / layout
    seed(root)
    if existing_history:
        baseline = read_baseline(root)
        assert save_batch(
            root, baseline, inspected(baseline.snapshot, "parameter/duration", "convert", {"value": 4}, reason="Earlier conversion.")
        ).can_save
    baseline = read_baseline(root)
    original = contents(root)

    def fail(*_args, **_kwargs):
        message = "injected final read failure"
        raise ValueError(message)

    monkeypatch.setattr(writer, "reload_candidate", fail)
    fields: Value = {"reason": "Retired draft."} if operation == "withdraw" else {"value": 3}
    extra = {} if operation == "withdraw" else {"reason": "Convert the draft."}
    result = save_batch(root, baseline, inspected(baseline.snapshot, "parameter/duration", operation, fields, **extra))
    assert not result.can_save and any("injected final read failure" in f.text for f in result.findings)
    assert contents(root) == original
