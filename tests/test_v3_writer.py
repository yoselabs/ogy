"""Atomic candidate storage through the shared batch validator (ogy-108i)."""

from concurrent.futures import ThreadPoolExecutor
from copy import copy, deepcopy
from dataclasses import replace
from pathlib import Path
from threading import Event
from typing import cast

import any_yaml
import pytest
from process_lock import ProcessLock
from tests.v3_records import write_answer

from ogy.v3 import publication, writer
from ogy.v3.assignments import prescriptions
from ogy.v3.candidates import option_snapshot, reviewed_history, same_projection
from ogy.v3.checks import check
from ogy.v3.cli import run
from ogy.v3.inspections import fingerprint
from ogy.v3.model import ApprovalClaim, EffectiveAnswer, Record, Value, record_data, same_literal
from ogy.v3.snapshot import LoadError, Snapshot, base_path, load
from ogy.v3.storage import StorageBaseline, read_baseline
from ogy.v3.storage_lock import lock_path
from ogy.v3.transactions import BatchPreview, preview_batch
from ogy.v3.writer import save_batch


def creates() -> Value:
    return {
        "members": [
            {"address": "area/work", "create": {"area": "work", "says": "Work."}},
            {"address": "parameter/duration", "create": {"area": "work", "value": 5}},
        ],
        "inspection": {"absent": ["area/work", "parameter/duration"]},
    }


def edit(snapshot: Snapshot, value: Value) -> Value:
    return {
        "members": [{"address": "parameter/duration", "patch": {"value": value}}],
        "inspection": {"targets": [{"address": "parameter/duration", "seen": fingerprint(snapshot.entries["parameter/duration"].data)}]},
    }


def carry_ids(batch: Value, preview: BatchPreview) -> Value:
    assert isinstance(batch, dict)
    return {**batch, "members": [member.data() for member in preview.members]}


def contents(root: Path) -> dict[str, tuple[bytes | None, int]]:
    return {
        path.relative_to(root).as_posix(): (path.read_bytes() if path.is_file() else None, path.stat().st_mode & 0o7777)
        for path in root.rglob("*")
    }


def test_save_reloads_partial_facts_and_stale_inspection_refuses_whole_batch(tmp_path):
    root = tmp_path / "entries"
    batch = creates()
    original = deepcopy(batch)
    result = save_batch(root, read_baseline(root, bootstrap=True), batch)
    assert result.can_save and batch == original
    inspected = read_baseline(root)
    assert not inspected.snapshot.errors and inspected.snapshot.entries["parameter/duration"].value("value") == 5
    assert save_batch(root, inspected, edit(inspected.snapshot, 3)).can_save
    before = contents(tmp_path)
    stale = save_batch(root, inspected, edit(inspected.snapshot, 2))
    assert stale.snapshot is None and any(f.check == "R2" for f in stale.findings)
    assert contents(tmp_path) == before
    assert load(root).entries["parameter/duration"].value("value") == 3


@pytest.mark.parametrize("bad", ["shape", "protected"])
def test_validation_refusal_leaves_original_bytes(tmp_path, bad):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    if bad == "protected":
        any_yaml.replace(
            root / "decision/policy.yml",
            {"kind": "decision", "id": "policy", "area": "work", "options": [{"id": "keep", "sets": {"parameter/duration": {"value": 5}}}]},
        )
        write_answer((root / "decision/policy.yml").parent.parent, "decision/policy", "keep")
    snapshot = read_baseline(root)
    batch = edit(snapshot.snapshot, 2)
    if bad == "shape":
        batch = cast(
            "Value",
            {
                "members": [
                    {"address": "area/new", "create": {"area": "new"}},
                    {"address": "parameter/duration", "patch": {"bogus": True}},
                ],
                "inspection": {"absent": ["area/new"]},
            },
        )
    before = contents(tmp_path)
    result = save_batch(root, snapshot, batch)
    assert result.snapshot is None and any(f.check == ("R1" if bad == "shape" else "R3") for f in result.findings)
    assert contents(tmp_path) == before


@pytest.mark.parametrize("origin", ["batch", "save-validation", "option", "nested"])
def test_writer_refuses_preview_snapshots_structurally(tmp_path, origin):
    """ogy-fmjr: replacing or projecting a preview cannot turn it into a writable baseline."""
    candidate = preview_batch(Snapshot(), creates(), preview_only=origin != "save-validation").snapshot
    assert candidate is not None
    if origin in {"option", "nested"}:
        candidate = option_snapshot(Snapshot() if origin == "option" else candidate, Record({"sets": {}}))
    result = save_batch(tmp_path / "entries", cast("StorageBaseline", replace(candidate)), creates())
    assert result.snapshot is None and any("preview" in f.text for f in result.findings)
    assert not (tmp_path / "entries").exists()


@pytest.mark.parametrize("literal", [".nan", ".inf", "-.inf", "-0.0", "0.0", "'1'", "'.nan'", "'-.inf'", "'-0.0'", "'1e3'"])
def test_reader_literals_survive_save_and_reload(tmp_path, literal):
    root = tmp_path / "entries"
    root.mkdir()
    (root / "parameter").mkdir()
    (root / "parameter/duration.yml").write_text(f"kind: parameter\nid: duration\narea: work\nvalue: {literal}\n")
    source = read_baseline(root)
    assert not source.snapshot.errors
    batch: Value = {"members": [{"address": "area/work", "create": {"area": "work"}}], "inspection": {"absent": ["area/work"]}}
    assert save_batch(root, source, batch).can_save
    reloaded = load(root)
    assert not reloaded.errors
    assert same_literal(record_data(source.snapshot.entries["parameter/duration"]), record_data(reloaded.entries["parameter/duration"]))


@pytest.mark.parametrize("value", ["x\x85y", ["x\x85y"]])
def test_writer_preserves_next_line_values(tmp_path, value):
    """shelf-akdx: any-yaml 0.2.1 preserves U+0085 through the real reader."""
    batch = creates()
    assert isinstance(batch, dict) and isinstance(batch["members"], list)
    batch["members"].append({"address": "parameter/preserved", "create": {"area": "work", "value": value}})
    assert isinstance(batch["inspection"], dict)
    batch["inspection"]["absent"] = ["area/work", "parameter/duration", "parameter/preserved"]
    root = tmp_path / "entries"
    result = save_batch(root, read_baseline(root, bootstrap=True), batch)
    assert result.can_save
    assert load(root).entries["parameter/preserved"].value("value") == value


def test_writer_preserves_next_line_in_nested_option_list(tmp_path):
    """shelf-akdx: preserve a list nested inside an option's prescription."""
    batch = creates()
    assert isinstance(batch, dict) and isinstance(batch["members"], list) and isinstance(batch["inspection"], dict)
    options: Value = [{"id": "keep", "sets": {"parameter/duration": {"value": ["a\x85b"]}}}]
    batch["members"].append({"address": "decision/policy", "create": {"area": "work", "options": options}})
    batch["inspection"]["absent"] = ["area/work", "parameter/duration", "decision/policy"]
    root = tmp_path / "entries"
    result = save_batch(root, read_baseline(root, bootstrap=True), batch)
    assert result.can_save
    assert record_data(load(root).entries["decision/policy"])["options"] == options


def test_unrelated_edit_preserves_existing_next_line_value(tmp_path):
    """shelf-akdx: an existing U+0085 value does not make unrelated edits unsaveable."""
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    any_yaml.replace(root / "parameter/preserved.yml", {"kind": "parameter", "id": "preserved", "area": "work", "value": "a\x85b"})
    baseline = read_baseline(root)
    result = save_batch(root, baseline, edit(baseline.snapshot, 3))
    assert result.can_save
    assert load(root).entries["parameter/preserved"].text("value") == "a\x85b"


def test_revised_t1_saves_and_reloads_with_the_same_handling_holes(tmp_path):
    batch = cast("Value", any_yaml.load_plain(Path("evals/T1-capture/revised/batch.yml").read_text(encoding="utf-8")))
    assert isinstance(batch, list)
    envelope: Value = {"members": batch, "inspection": {"absent": [m["address"] for m in batch if isinstance(m, dict)]}}
    expected = preview_batch(Snapshot(), envelope)
    result = save_batch(tmp_path / "entries", read_baseline(tmp_path / "entries", bootstrap=True), envelope)
    assert result.can_save and expected.snapshot is not None
    reloaded = load(tmp_path / "entries")
    assert not reloaded.errors and len(reloaded.entries) == 38
    assert same_literal(
        {a: record_data(e) for a, e in expected.snapshot.entries.items()}, {a: record_data(e) for a, e in reloaded.entries.items()}
    )

    def holes(findings):
        return {(f.identity, f.obligation, f.result) for f in findings if f.check in {"C5d", "C5f"}}

    assert len(holes(check(reloaded))) == 14
    assert holes(check(reloaded)) == holes(expected.findings)


def test_lock_contention_refuses_without_touching_the_base(tmp_path):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    snapshot = read_baseline(root)
    before = contents(tmp_path)
    with ProcessLock.acquire_exclusive(lock_path(root)):
        result = save_batch(root, snapshot, edit(snapshot.snapshot, 3))
    assert result.snapshot is None and any("writer holds" in f.text for f in result.findings)
    assert contents(tmp_path) == before


def test_concurrent_writers_leave_one_complete_candidate(tmp_path, monkeypatch):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    snapshot = read_baseline(root)
    publishing, release = (Event(), Event())
    original = publication.atomic_replace_bytes

    def pause(path, value):
        if not path.is_relative_to(root) and path != base_path(root):
            original(path, value)
            return
        publishing.set()
        assert release.wait(10)
        original(path, value)

    monkeypatch.setattr(publication, "atomic_replace_bytes", pause)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(save_batch, root, snapshot, edit(snapshot.snapshot, 3))
        try:
            assert publishing.wait(10)
            second = pool.submit(save_batch, root, snapshot, edit(snapshot.snapshot, 2)).result(timeout=10)
            assert second.snapshot is None and any("writer holds" in f.text for f in second.findings)
        finally:
            release.set()
        assert first.result(timeout=10).can_save
    reloaded = load(root)
    assert not reloaded.errors and reloaded.entries["parameter/duration"].value("value") == 3
    assert not save_batch(root, snapshot, edit(snapshot.snapshot, 2)).can_save


@pytest.mark.parametrize("step", range(2))
@pytest.mark.parametrize("after", [False, True])
@pytest.mark.parametrize("failure", [RuntimeError, KeyboardInterrupt])
def test_each_publication_failure_rolls_back_exact_bytes_and_new_files(tmp_path, monkeypatch, step, *, after, failure):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    (root / "notes.txt").write_text("Keep this non-YAML file unchanged.", encoding="utf-8")
    path = root / "parameter/duration.yml"
    path.write_bytes(path.read_bytes() + b"# preserve these original bytes\r\n")
    path.chmod(0o640)
    snapshot = read_baseline(root)
    batch = edit(snapshot.snapshot, 3)
    assert isinstance(batch, dict) and isinstance(batch["members"], list) and isinstance(batch["inspection"], dict)
    batch["members"].append({"address": "term/new", "create": {"area": "work", "says": "New."}})
    batch["inspection"]["absent"] = ["term/new"]
    before = contents(tmp_path)
    directories = {p for p in tmp_path.rglob("*") if p.is_dir()}
    original = publication.atomic_replace_bytes
    calls = 0

    def fail(path, value):
        nonlocal calls
        if not path.is_relative_to(root) and path != base_path(root):
            original(path, value)
            return
        index = calls
        calls += 1
        message = "injected publication failure"
        if index == step and (not after):
            raise failure(message)
        original(path, value)
        if index == step and after:
            raise failure(message)

    with monkeypatch.context() as patch:
        patch.setattr(publication, "atomic_replace_bytes", fail)
        with pytest.raises(failure, match="injected"):
            save_batch(root, snapshot, batch)
    assert contents(tmp_path) == before
    assert {p for p in tmp_path.rglob("*") if p.is_dir()} == directories
    reloaded = load(root)
    assert not reloaded.errors and reloaded.entries["parameter/duration"].value("value") == 5
    assert save_batch(root, snapshot, batch).can_save


@pytest.mark.parametrize("step", range(3))
def test_bootstrap_publication_failure_restores_absence(tmp_path, monkeypatch, step):
    root = tmp_path / "entries"
    original = publication.atomic_replace_bytes
    calls = 0

    def fail(path, value):
        nonlocal calls
        if not path.is_relative_to(root) and path != base_path(root):
            original(path, value)
            return
        index = calls
        calls += 1
        original(path, value)
        if index == step:
            message = "injected bootstrap failure"
            raise OSError(message)

    with monkeypatch.context() as patch:
        patch.setattr(publication, "atomic_replace_bytes", fail)
        with pytest.raises(OSError, match="injected"):
            save_batch(root, read_baseline(root, bootstrap=True), creates())
    assert not root.exists() and (not (tmp_path / "base.yml").exists())
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save


def test_put_saves_only_inspected_batches_and_preview_stays_read_only(tmp_path, capsys):
    root = tmp_path / "entries"
    path = tmp_path / "batch.yml"
    any_yaml.replace(path, creates())
    before = contents(tmp_path)
    assert run(["put", str(root), "--file", str(path), "--preview"]) == 0
    assert "preview valid; no files saved" in capsys.readouterr().out
    assert contents(tmp_path) == before and (not root.exists())
    assert run(["put", str(root), "--file", str(path)]) == 0
    assert "candidate saved atomically" in capsys.readouterr().out
    assert load(root).entries["parameter/duration"].value("value") == 5
    any_yaml.replace(path, [{"address": "parameter/duration", "patch": {"value": 2}}])
    before = contents(tmp_path)
    assert run(["put", str(root), "--file", str(path)]) == 3
    assert "R2" in capsys.readouterr().out
    assert contents(tmp_path) == before


def test_failure_after_publishing_a_reviewed_withdrawal_restores_the_base(tmp_path, monkeypatch):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    any_yaml.replace(
        root / "decision/policy.yml",
        {"kind": "decision", "id": "policy", "area": "work", "options": [{"id": "remove", "sets": {"parameter/duration": None}}]},
    )
    write_answer((root / "decision/policy.yml").parent.parent, "decision/policy", "remove", pending=True)
    snapshot = read_baseline(root)
    batch: Value = {
        "members": [
            {"address": "area/work", "patch": {"says": "Updated work."}},
            {"address": "parameter/duration", "withdraw": {"reason": "Retire the reviewed draft."}},
        ],
        "inspection": {
            "targets": [
                {"address": target, "seen": fingerprint(snapshot.snapshot.entries[target].data)}
                for target in ("area/work", "parameter/duration")
            ]
        },
    }
    (root / "parameter/duration.yml").chmod(0o640)
    before = contents(tmp_path)
    candidate = preview_batch(snapshot.snapshot, batch).snapshot
    assert candidate is not None
    original = Path.unlink

    def fail(path, *args, **kwargs):
        original(path, *args, **kwargs)
        if path == root / "parameter/duration.yml":
            message = "injected removal publication failure"
            raise OSError(message)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "unlink", fail)
        with pytest.raises(OSError, match="injected"):
            save_batch(root, snapshot, batch)
    assert contents(tmp_path) == before and (not load(root).errors)
    assert save_batch(root, snapshot, batch).can_save
    loaded = load(root)
    assert not loaded.errors and "parameter/duration" not in loaded.entries
    assert "duration" in loaded.reserved_ids
    old = record_data(snapshot.snapshot.entries["parameter/duration"])
    assert loaded.history.resolve("parameter/duration", fingerprint(old), loaded.entries) == old


def test_preview_and_save_preserve_inspected_answers(tmp_path):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    any_yaml.replace(
        root / "decision/policy.yml",
        {
            "kind": "decision",
            "id": "policy",
            "area": "work",
            "options": [{"id": "keep", "sets": {"parameter/duration": {"value": 5}}}],
        },
    )
    write_answer(root, "decision/policy", "keep", identity="review")
    source = read_baseline(root)
    source.snapshot.answers = reviewed_history(source.snapshot)
    batch = edit(source.snapshot, 2)
    preview = preview_batch(source.snapshot, batch)
    assert preview.snapshot is None and any(f.check == "R3" for f in preview.findings)
    before = contents(tmp_path)
    saved = save_batch(root, source, batch)
    assert saved.snapshot is None and saved.findings == preview.findings
    assert contents(tmp_path) == before


def test_preview_and_save_preserve_approval_claims(tmp_path):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    source = read_baseline(root)
    source.snapshot.approval_claims = (ApprovalClaim("parameter/duration", (("value",),)),)
    batch = edit(source.snapshot, 2)
    preview = preview_batch(source.snapshot, batch)
    saved = save_batch(root, source, batch)
    assert preview.can_save and saved.can_save
    assert any(f.check == "C10a" for f in preview.findings)
    assert saved.findings == preview.findings
    assert saved.snapshot is not None and saved.snapshot.approval_claims == source.snapshot.approval_claims


@pytest.mark.parametrize("explicit", [False, True])
def test_serialized_direct_fill_refuses_without_publishing(tmp_path, *, explicit):
    """ogy-ul5v must not become a successful persistence of unreadable storage."""
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    source = read_baseline(root)
    step: Value = {"does": {"fill": "job"}, **({"id": "work"} if explicit else {})}
    batch: Value = {"members": [{"address": "flow/f", "create": {"area": "work", "steps": [step]}}], "inspection": {"absent": ["flow/f"]}}
    preview = preview_batch(source.snapshot, batch)
    assert not preview.can_save and any(f.check == "R1" for f in preview.findings)
    before = contents(tmp_path)
    result = save_batch(root, source, batch)
    assert result.snapshot is None and any(f.check == "R1" for f in result.findings)
    assert result.findings == preview.findings
    assert contents(tmp_path) == before


@pytest.mark.parametrize("failure", ["exception", "errors", "different"])
def test_final_reload_failure_is_inside_rollback(tmp_path, monkeypatch, failure):

    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    source = read_baseline(root)
    before = contents(tmp_path)
    original = writer.load_locked
    calls = 0

    def failing_reload(path, **kwargs):
        nonlocal calls
        if path == root:
            calls += 1
        loaded = original(path, **kwargs)
        if path == root and calls == 2:
            if failure == "exception":
                message = "injected final reload failure"
                raise OSError(message)
            if failure == "errors":
                loaded.errors.append(LoadError("parameter/duration", "injected reload error"))
            else:
                loaded.entries.pop("parameter/duration")
        return loaded

    with monkeypatch.context() as patch:
        patch.setattr(writer, "load_locked", failing_reload)
        patch.setattr(publication, "load_locked", failing_reload)
        try:
            result = save_batch(root, source, edit(source.snapshot, 2))
        except OSError:
            assert failure == "exception"
        else:
            assert result.snapshot is None
    assert contents(tmp_path) == before


@pytest.mark.parametrize("clone", [copy, deepcopy, lambda value: value])
def test_reconstructed_preview_cannot_be_a_storage_baseline(tmp_path, clone):
    candidate = preview_batch(Snapshot(), creates()).snapshot
    assert candidate is not None
    reconstructed = clone(Snapshot(entries=deepcopy(candidate.entries), context=candidate.context))
    before = contents(tmp_path)
    result = save_batch(tmp_path / "entries", cast("StorageBaseline", reconstructed), creates())
    assert result.snapshot is None
    assert contents(tmp_path) == before


def test_locked_reread_keeps_integrity_errors_with_effective_answers(tmp_path):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    any_yaml.replace(
        root / "decision/policy.yml",
        {"kind": "decision", "id": "policy", "area": "work", "options": [{"id": "keep", "sets": {"parameter/duration": {"value": 5}}}]},
    )
    write_answer((root / "decision/policy.yml").parent.parent, "decision/policy", "keep")
    source = read_baseline(root)
    any_yaml.replace(root / "term/broken.yml", "not an entry")
    batch: Value = {
        "members": [{"address": "area/work", "patch": {"says": "Changed."}}],
        "inspection": {"targets": [{"address": "area/work", "seen": fingerprint(source.snapshot.entries["area/work"].data)}]},
    }
    before = contents(tmp_path)
    saved = save_batch(root, source, batch)
    assert saved.snapshot is None and any(f.check == "R1" for f in saved.findings)
    assert contents(tmp_path) == before


@pytest.mark.parametrize("change", ["collision", "addition", "edit", "removal"])
def test_allocation_changes_refuse_but_unrelated_edits_pass(tmp_path, change):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    any_yaml.replace(root / "flow/f.yml", {"kind": "flow", "id": "f", "area": "work"})
    if change in {"edit", "removal"}:
        any_yaml.replace(root / "term/unrelated.yml", {"kind": "term", "id": "unrelated", "area": "work", "says": "Before."})
    source = read_baseline(root)
    batch: Value = {
        "members": [{"address": "flow/f", "patch": {"steps": [{"does": "New."}]}}],
        "inspection": {"targets": [{"address": "flow/f", "seen": fingerprint(source.snapshot.entries["flow/f"].data)}]},
    }
    preview = preview_batch(source.snapshot, batch)
    assert preview.snapshot is not None
    identity = preview.snapshot.entries["flow/f"].records("steps")[0].text("id")
    if change != "collision":
        batch = carry_ids(batch, preview)
    if change == "collision":
        any_yaml.replace(
            root / "decision/reservation.yml",
            {
                "kind": "decision",
                "id": "reservation",
                "area": "work",
                "options": [{"id": "keep", "sets": {"flow/f": {"steps": [{"id": identity, "does": "Other."}]}}}],
            },
        )
    elif change == "removal":
        (root / "term/unrelated.yml").unlink()
    else:
        any_yaml.replace(root / "term/unrelated.yml", {"kind": "term", "id": "unrelated", "area": "work", "says": "Unrelated."})
    before = contents(tmp_path)
    saved = save_batch(root, source, batch)
    if change == "collision":
        assert saved.snapshot is None and any(f.check == "R2" for f in saved.findings)
        assert contents(tmp_path) == before
    else:
        assert saved.snapshot is not None
        assert saved.snapshot.entries["flow/f"].records("steps")[0].text("id") == identity
        assert ("term/unrelated" in saved.snapshot.entries) == (change != "removal")


def test_empty_bare_batches_cannot_publish_even_with_save_validation(tmp_path):
    assert not preview_batch(Snapshot(), [], preview_only=False).can_save
    before = contents(tmp_path)
    assert not save_batch(tmp_path / "entries", read_baseline(tmp_path / "entries", bootstrap=True), []).can_save
    assert contents(tmp_path) == before


def test_refused_nested_bootstrap_leaves_no_artifacts(tmp_path):
    root = tmp_path / "new/nested/entries"
    before = contents(tmp_path)
    batch: Value = {"members": [{"address": "area/work", "create": {"bogus": True}}], "inspection": {"absent": ["area/work"]}}
    assert not save_batch(root, read_baseline(root, bootstrap=True), batch).can_save
    assert contents(tmp_path) == before


@pytest.mark.parametrize("clone", [copy, deepcopy])
def test_storage_reader_baselines_survive_copying_but_not_reconstruction(tmp_path, clone):
    root = tmp_path / "entries"
    baseline = read_baseline(root, bootstrap=True)
    with pytest.raises(TypeError, match="storage baselines"):
        StorageBaseline()
    candidate = preview_batch(baseline.snapshot, creates()).snapshot
    assert candidate is not None
    with pytest.raises(TypeError):
        replace(baseline, snapshot=candidate)
    assert save_batch(root, clone(baseline), creates()).can_save


def test_unrebuildable_reviewed_prescriptions_are_refused_explicitly(tmp_path):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    baseline.snapshot.answers = (
        EffectiveAnswer("review", "decision/policy", Record({"id": "keep", "sets": {"parameter/duration": {"value": 5}}})),
    )
    batch: Value = {
        "members": [{"address": "area/work", "patch": {"says": "Changed."}}],
        "inspection": {"targets": [{"address": "area/work", "seen": fingerprint(baseline.snapshot.entries["area/work"].data)}]},
    }
    assert preview_batch(baseline.snapshot, batch).can_save
    before = contents(tmp_path)
    result = save_batch(root, baseline, batch)
    assert result.snapshot is None and any("reviewed prescriptions" in f.text for f in result.findings)
    assert contents(tmp_path) == before


def test_pending_reviewed_answers_cannot_be_silently_lost_on_save(tmp_path):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    baseline.snapshot.answers = (EffectiveAnswer("pending", "decision/policy", Record({"id": "keep", "sets": {}}), effective=False),)
    batch = edit(baseline.snapshot, 2)
    assert preview_batch(baseline.snapshot, batch).can_save
    before = contents(tmp_path)
    saved = save_batch(root, baseline, batch)
    assert saved.snapshot is None and any("reviewed answer history" in f.text for f in saved.findings)
    assert contents(tmp_path) == before


def test_retired_identity_reservations_roundtrip_in_durable_events(tmp_path):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    any_yaml.replace(root / "flow/f.yml", {"kind": "flow", "id": "f", "area": "work", "steps": [{"id": "old", "does": "Work."}]})
    baseline = read_baseline(root)
    batch: Value = {
        "members": [{"address": "flow/f", "patch": {"steps": []}}],
        "inspection": {"targets": [{"address": "flow/f", "seen": fingerprint(baseline.snapshot.entries["flow/f"].data)}]},
    }
    assert preview_batch(baseline.snapshot, batch).can_save
    result = save_batch(root, baseline, batch)
    assert result.can_save
    assert ("flow/f#steps", "old") in read_baseline(root).snapshot.reserved_parts


@pytest.mark.parametrize("layout", ["entries", "direct"])
@pytest.mark.parametrize("scenario", ["empty", "bootstrap", "anonymous", "inline", "reviewed-literals", "claims", "literals", "t1"])
def test_saveable_candidates_round_trip_through_the_real_reader(tmp_path, layout, scenario):
    """Shared invariant: meanings, reviewed prescriptions, identities and complete findings match preview."""
    root = tmp_path / "store" / ("entries" if layout == "entries" else "facts")
    if scenario in {"anonymous", "inline", "reviewed-literals", "claims"}:
        assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    if scenario in {"inline", "reviewed-literals"}:
        value = 5 if scenario == "inline" else float("nan")
        any_yaml.replace(root / "parameter/duration.yml", {"kind": "parameter", "id": "duration", "area": "work", "value": value})
        any_yaml.replace(
            root / "decision/policy.yml",
            {
                "kind": "decision",
                "id": "policy",
                "area": "work",
                "options": [{"id": "keep", "sets": {"parameter/duration": {"value": value}}}],
            },
        )
        write_answer((root / "decision/policy.yml").parent.parent, "decision/policy", "keep")
    baseline = read_baseline(root, bootstrap=True)
    batch: Value = creates()
    if scenario == "empty":
        batch = {"members": [], "inspection": {}}
    elif scenario == "anonymous":
        batch = {
            "members": [{"address": "flow/f", "create": {"area": "work", "steps": [{"does": "Work."}]}}],
            "inspection": {"absent": ["flow/f"]},
        }
    elif scenario in {"inline", "reviewed-literals"}:
        batch = {
            "members": [{"address": "area/work", "patch": {"says": "Updated."}}],
            "inspection": {"targets": [{"address": "area/work", "seen": fingerprint(baseline.snapshot.entries["area/work"].data)}]},
        }
    elif scenario == "claims":
        baseline.snapshot.approval_claims = (ApprovalClaim("parameter/duration", (("value",),)),)
        batch = edit(baseline.snapshot, 3)
    elif scenario == "literals":
        batch = {
            "members": [
                {
                    "address": "parameter/values",
                    "create": {"area": "work", "value": [float("nan"), float("inf"), -float("inf"), -0.0, 0.0, "1", ".nan"]},
                }
            ],
            "inspection": {"absent": ["parameter/values"]},
        }
    elif scenario == "t1":
        members = cast("Value", any_yaml.load_plain(Path("evals/T1-capture/revised/batch.yml").read_text(encoding="utf-8")))
        assert isinstance(members, list)
        batch = {"members": members, "inspection": {"absent": [member["address"] for member in members if isinstance(member, dict)]}}
    expected = preview_batch(baseline.snapshot, batch)
    assert expected.can_save and expected.snapshot is not None
    batch = carry_ids(batch, expected)
    result = save_batch(root, baseline, batch)
    assert result.can_save and result.snapshot is not None
    decoded = read_baseline(root).snapshot
    decoded.approval_claims = baseline.snapshot.approval_claims
    assert not decoded.errors and base_path(root).is_file()
    assert same_projection(expected.snapshot, decoded)
    assert same_literal(
        [{"answer": p.answer, "target": p.target, "path": list(p.path), "value": p.value} for p in prescriptions(expected.snapshot)],
        [{"answer": p.answer, "target": p.target, "path": list(p.path), "value": p.value} for p in prescriptions(decoded)],
    )
    assert [(f.identity, f.text, f.obligation, f.result) for f in check(decoded)] == [
        (f.identity, f.text, f.obligation, f.result) for f in expected.findings
    ]


def test_lock_metadata_has_a_stable_external_location_and_released_lifecycle(tmp_path):
    root = tmp_path / "new/entries"
    path = lock_path(root)
    assert not path.is_relative_to(tmp_path)
    assert path == lock_path(root.parent / "other/../entries")
    batch: Value = {"members": [{"address": "area/work", "create": {"bogus": True}}], "inspection": {"absent": ["area/work"]}}
    before = contents(tmp_path)
    assert not save_batch(root, read_baseline(root, bootstrap=True), batch).can_save
    assert contents(tmp_path) == before
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    inode = path.stat().st_ino
    with ProcessLock.acquire_exclusive(path):
        pass
    assert path.stat().st_ino == inode
