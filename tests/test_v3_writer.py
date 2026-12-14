"""Atomic candidate storage through the shared batch validator (ogy-108i)."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from threading import Event
from typing import cast

import any_yaml
import pytest
from process_lock import ProcessLock

from ogy.v3.candidates import option_snapshot
from ogy.v3.checks import check
from ogy.v3.cli import run
from ogy.v3.inspections import fingerprint
from ogy.v3.model import Record, Value, record_data, same_literal
from ogy.v3.snapshot import Snapshot, load
from ogy.v3.transactions import preview_batch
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


def contents(root: Path) -> dict[str, bytes]:
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in root.rglob("*.yml") if path.is_file()}


def test_save_reloads_partial_facts_and_stale_inspection_refuses_whole_batch(tmp_path):
    root = tmp_path / "entries"
    batch = creates()
    original = deepcopy(batch)
    result = save_batch(root, Snapshot(), batch)
    assert result.can_save and batch == original
    inspected = load(root)
    assert not inspected.errors and inspected.entries["parameter/duration"].value("value") == 5
    assert save_batch(root, inspected, edit(inspected, 3)).can_save
    before = contents(tmp_path)
    stale = save_batch(root, inspected, edit(inspected, 2))
    assert stale.snapshot is None and any(f.check == "R2" for f in stale.findings)
    assert contents(tmp_path) == before
    assert load(root).entries["parameter/duration"].value("value") == 3


@pytest.mark.parametrize("bad", ["shape", "protected"])
def test_validation_refusal_leaves_original_bytes(tmp_path, bad):
    root = tmp_path / "entries"
    assert save_batch(root, Snapshot(), creates()).can_save
    if bad == "protected":
        any_yaml.replace(
            root / "decision/policy.yml",
            {
                "kind": "decision",
                "id": "policy",
                "area": "work",
                "options": [{"id": "keep", "sets": {"parameter/duration": {"value": 5}}}],
                "answer": {"chose": "keep"},
            },
        )
    snapshot = load(root)
    batch = edit(snapshot, 2)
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
    result = save_batch(tmp_path / "entries", replace(candidate), creates())
    assert result.snapshot is None and any("preview" in f.text for f in result.findings)
    assert not (tmp_path / "entries").exists()


@pytest.mark.parametrize("literal", [".nan", ".inf", "-.inf", "-0.0", "0.0", "'1'", "'.nan'", "'-.inf'", "'-0.0'", "'1e3'"])
def test_reader_literals_survive_save_and_reload(tmp_path, literal):
    root = tmp_path / "entries"
    root.mkdir()
    (root / "parameter").mkdir()
    (root / "parameter/duration.yml").write_text(f"kind: parameter\nid: duration\narea: work\nvalue: {literal}\n")
    source = load(root)
    assert not source.errors
    batch: Value = {"members": [{"address": "area/work", "create": {"area": "work"}}], "inspection": {"absent": ["area/work"]}}
    assert save_batch(root, source, batch).can_save
    reloaded = load(root)
    assert not reloaded.errors
    assert same_literal(record_data(source.entries["parameter/duration"]), record_data(reloaded.entries["parameter/duration"]))


@pytest.mark.parametrize("value", ["x\u0085y", ["x\u0085y"]])
def test_writer_refuses_lossy_next_line_values(tmp_path, value):
    """shelf-akdx: any-yaml drops U+0085; refuse before publishing any member."""
    batch = creates()
    assert isinstance(batch, dict) and isinstance(batch["members"], list)
    batch["members"].append({"address": "parameter/lossy", "create": {"area": "work", "value": value}})
    assert isinstance(batch["inspection"], dict)
    batch["inspection"]["absent"] = ["area/work", "parameter/duration", "parameter/lossy"]
    result = save_batch(tmp_path / "entries", Snapshot(), batch)
    assert result.snapshot is None and any("U+0085" in f.text for f in result.findings)
    assert not (tmp_path / "entries").exists()


def test_revised_t1_saves_and_reloads_with_the_same_handling_holes(tmp_path):
    batch = cast("Value", any_yaml.load_plain(Path("evals/T1-capture/revised/batch.yml").read_text(encoding="utf-8")))
    assert isinstance(batch, list)
    envelope: Value = {"members": batch, "inspection": {"absent": [m["address"] for m in batch if isinstance(m, dict)]}}
    expected = preview_batch(Snapshot(), envelope)
    result = save_batch(tmp_path / "entries", Snapshot(), envelope)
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
    assert save_batch(root, Snapshot(), creates()).can_save
    snapshot = load(root)
    before = contents(tmp_path)
    with ProcessLock.acquire_exclusive(tmp_path / ".entries.ogy.lock"):
        result = save_batch(root, snapshot, edit(snapshot, 3))
    assert result.snapshot is None and any("writer holds" in f.text for f in result.findings)
    assert contents(tmp_path) == before


def test_concurrent_writers_leave_one_complete_candidate(tmp_path, monkeypatch):
    root = tmp_path / "entries"
    assert save_batch(root, Snapshot(), creates()).can_save
    snapshot = load(root)
    publishing, release = Event(), Event()
    original = any_yaml.replace

    def pause(path, value):
        publishing.set()
        assert release.wait(10)
        original(path, value)

    monkeypatch.setattr(any_yaml, "replace", pause)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(save_batch, root, snapshot, edit(snapshot, 3))
        try:
            assert publishing.wait(10)
            second = pool.submit(save_batch, root, snapshot, edit(snapshot, 2)).result(timeout=10)
            assert second.snapshot is None and any("writer holds" in f.text for f in second.findings)
        finally:
            release.set()
        assert first.result(timeout=10).can_save
    reloaded = load(root)
    assert not reloaded.errors and reloaded.entries["parameter/duration"].value("value") == 3
    assert not save_batch(root, snapshot, edit(snapshot, 2)).can_save


@pytest.mark.parametrize("step", range(4))
@pytest.mark.parametrize("after", [False, True])
@pytest.mark.parametrize("failure", [RuntimeError, KeyboardInterrupt])
def test_each_publication_failure_rolls_back_exact_bytes_and_new_files(tmp_path, monkeypatch, step, *, after, failure):
    root = tmp_path / "entries"
    assert save_batch(root, Snapshot(), creates()).can_save
    path = root / "parameter/duration.yml"
    path.write_bytes(path.read_bytes() + b"# preserve these original bytes\r\n")
    snapshot = load(root)
    batch = edit(snapshot, 3)
    assert isinstance(batch, dict) and isinstance(batch["members"], list) and isinstance(batch["inspection"], dict)
    batch["members"].append({"address": "term/new", "create": {"area": "work", "says": "New."}})
    batch["inspection"]["absent"] = ["term/new"]
    before = contents(tmp_path)
    directories = {p for p in tmp_path.rglob("*") if p.is_dir()}
    original = any_yaml.replace
    calls = 0

    def fail(path, value):
        nonlocal calls
        index = calls
        calls += 1
        message = "injected publication failure"
        if index == step and not after:
            raise failure(message)
        original(path, value)
        if index == step and after:
            raise failure(message)

    with monkeypatch.context() as patch:
        patch.setattr(any_yaml, "replace", fail)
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
    original = any_yaml.replace
    calls = 0

    def fail(path, value):
        nonlocal calls
        index = calls
        calls += 1
        original(path, value)
        if index == step:
            message = "injected bootstrap failure"
            raise OSError(message)

    with monkeypatch.context() as patch:
        patch.setattr(any_yaml, "replace", fail)
        with pytest.raises(OSError, match="injected"):
            save_batch(root, Snapshot(), creates())
    assert not root.exists() and not (tmp_path / "base.yml").exists()
    assert save_batch(root, Snapshot(), creates()).can_save


def test_put_saves_only_inspected_batches_and_preview_stays_read_only(tmp_path, capsys):
    root = tmp_path / "entries"
    path = tmp_path / "batch.yml"
    any_yaml.replace(path, creates())
    before = contents(tmp_path)
    assert run(["put", str(root), "--file", str(path), "--preview"]) == 0
    assert "preview valid; no files saved" in capsys.readouterr().out
    assert contents(tmp_path) == before and not root.exists()
    assert run(["put", str(root), "--file", str(path)]) == 0
    assert "candidate saved atomically" in capsys.readouterr().out
    assert load(root).entries["parameter/duration"].value("value") == 5
    any_yaml.replace(path, [{"address": "parameter/duration", "patch": {"value": 2}}])
    before = contents(tmp_path)
    assert run(["put", str(root), "--file", str(path)]) == 3
    assert "R2" in capsys.readouterr().out
    assert contents(tmp_path) == before


def test_failure_after_publishing_an_existing_effective_removal_restores_the_base(tmp_path, monkeypatch):
    root = tmp_path / "entries"
    assert save_batch(root, Snapshot(), creates()).can_save
    any_yaml.replace(
        root / "decision/policy.yml",
        {
            "kind": "decision",
            "id": "policy",
            "area": "work",
            "options": [{"id": "remove", "sets": {"parameter/duration": None}}],
            "answer": {"chose": "remove"},
        },
    )
    snapshot = load(root)
    batch: Value = {
        "members": [{"address": "area/work", "patch": {"says": "Updated work."}}],
        "inspection": {"targets": [{"address": "area/work", "seen": fingerprint(snapshot.entries["area/work"].data)}]},
    }
    before = contents(tmp_path)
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
    assert contents(tmp_path) == before and not load(root).errors
    assert save_batch(root, snapshot, batch).can_save
    assert "parameter/duration" not in load(root).entries
