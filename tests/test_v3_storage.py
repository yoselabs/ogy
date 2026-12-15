"""Inspected reservations and projected identity normalization (ogy-108i)."""

import ast
import errno
import os
from pathlib import Path
from typing import cast

import any_yaml
import pytest
from tests.test_v3_history import event
from tests.test_v3_writer import contents, creates, edit
from tests.v3_history import retain_loss
from tests.v3_records import write_answer

from ogy.v3 import git_reader, writer
from ogy.v3 import snapshot as snapshot_module
from ogy.v3.candidates import reviewed_history, same_projection
from ogy.v3.cli import run
from ogy.v3.inspections import fingerprint
from ogy.v3.model import EffectiveAnswer, Record, Value, record_data
from ogy.v3.snapshot import base_path, load
from ogy.v3.storage import read_baseline
from ogy.v3.transactions import preview_batch
from ogy.v3.writer import save_batch


def path_predicate_calls(source):
    tree = ast.parse(source)
    predicates = {"exists", "is_dir", "is_file", "isdir", "isfile"}
    imported = {
        alias.asname or alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module == "os.path"
        for alias in node.names
        if alias.name in predicates
    }
    return [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and (
            (isinstance(node.func, ast.Attribute) and node.func.attr in predicates)
            or (isinstance(node.func, ast.Name) and node.func.id in imported)
        )
    ]


@pytest.mark.parametrize(
    "source",
    [
        "path.exists()",
        "path.is_dir()",
        "path.is_file()",
        "os.path.exists(p)",
        "os.path.isfile(p)",
        "os.path.isdir(p)",
        "import os.path as paths; paths.isfile(p)",
        "from os.path import exists; exists(p)",
        "from os.path import isfile; isfile(p)",
        "from os.path import isdir as directory; directory(p)",
        "from os.path import exists as present; present(p)",
    ],
)
def test_storage_predicate_guard_detects_alternative_spellings(source):
    assert path_predicate_calls(source)


def test_storage_has_no_error_swallowing_path_predicates():
    """ogy-o8rp: all storage classification uses the explicit inspector."""
    source = Path(__file__).parents[1] / "src/ogy/v3"
    violations = []
    for path in source.rglob("*.py"):
        violations.extend((path.name, line) for line in path_predicate_calls(path.read_text(encoding="utf-8")))
    assert not violations


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("failure", [errno.EIO, errno.EACCES])
def test_locked_envelope_inspection_failure_preserves_constitution(tmp_path, monkeypatch, layout, failure):
    """ogy-o8rp: an unreadable envelope is never an absent default envelope."""
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    envelope = base_path(root)
    envelope.write_text("# Keep this envelope.\nformat: ogy-v3\nconstitution: area/work\n", encoding="utf-8")
    envelope.chmod(0o640)
    baseline = read_baseline(root)
    assert not baseline.snapshot.errors
    before = contents(tmp_path)
    original_stat, original_acquire = os.stat, writer.acquire
    active, injected = [], []

    def acquire(*args):
        active.append(True)
        return original_acquire(*args)

    def inspect(path, *args, **kwargs):
        if active and path == envelope and not injected:
            injected.append(True)
            raise OSError(failure, "injected envelope inspection failure", str(path))
        return original_stat(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(writer, "acquire", acquire)
        patch.setattr(os, "stat", inspect)
        result = save_batch(root, baseline, edit(baseline.snapshot, 3))
    assert injected and not result.can_save
    assert any(finding.check == "R1" for finding in result.findings)
    assert contents(tmp_path) == before
    assert load(root).context.constitution == "area/work"


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("failure", ["io", "permission", "invalid", "git", "absent"])
def test_repository_discovery_only_tolerates_genuine_absence(tmp_path, monkeypatch, layout, failure):
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    before = contents(tmp_path)
    causes = {
        "io": OSError(errno.EIO, "injected repository I/O failure"),
        "permission": PermissionError(errno.EACCES, "injected repository permission failure"),
        "invalid": ValueError("injected invalid repository"),
        "git": git_reader.GitError("injected repository discovery failure"),
        "absent": git_reader.GitError(
            "git rev-parse exited 128",
            output="fatal: not a git repository (or any of the parent directories): .git\n",
        ),
    }
    original, original_acquire = git_reader.repository_root, writer.acquire
    active, injected = [], []

    def acquire(*args):
        active.append(True)
        return original_acquire(*args)

    def discover(path, **kwargs):
        if active and path == Path.cwd() and not injected:
            injected.append(True)
            raise causes[failure]
        return original(path, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(writer, "acquire", acquire)
        patch.setattr(git_reader, "repository_root", discover)
        patch.setattr(snapshot_module, "repository_root", discover)
        result = save_batch(root, baseline, edit(baseline.snapshot, 3))
    assert injected
    assert result.can_save is (failure == "absent")
    if failure != "absent":
        assert any(finding.check == "R1" for finding in result.findings)
        assert contents(tmp_path) == before


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("mode", ["events", "patch-and-events", "patch"])
@pytest.mark.parametrize("hypothetical", [False, True])
def test_hypothetical_reader_baselines_cannot_publish(tmp_path, layout, mode, hypothetical):
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    five = record_data(baseline.snapshot.entries["parameter/duration"])
    after = {**five, "value": 3} if mode != "events" else five
    events: dict[str, Value] = (
        {}
        if mode == "patch"
        else {"stored": event("put", {"parameter/duration": fingerprint(five)}, {"parameter/duration": fingerprint(after)})}
    )
    batch: Value = {"members": [], "inspection": {}} if mode == "events" else edit(baseline.snapshot, 3)
    baseline.snapshot.hypothetical = hypothetical
    before = contents(tmp_path)
    result = save_batch(root, baseline, batch, events=events)
    assert result.can_save is not hypothetical
    if hypothetical:
        assert contents(tmp_path) == before
        assert any("hypothetical" in finding.text for finding in result.findings)


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_root_classification_is_reused_through_the_complete_read(tmp_path, monkeypatch, layout):
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    original, inspections = Path.stat, []

    def inspect(path, *args, **kwargs):
        if path == root:
            inspections.append(True)
            if len(inspections) > 1:
                raise OSError(5, "injected repeated root classification")
        return original(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "stat", inspect)
        snapshot = load(root)
    assert not snapshot.errors and len(inspections) == 1
    assert set(snapshot.entries) == {"area/work", "parameter/duration"}


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("state", ["absent", "file", "dangling-symlink"])
def test_bootstrap_accepts_only_genuine_root_absence(tmp_path, layout, state):
    root = tmp_path / layout
    if state == "file":
        root.write_text("An ordinary file.", encoding="utf-8")
    elif state == "dangling-symlink":
        root.symlink_to(tmp_path / "missing-target", target_is_directory=True)
    baseline = read_baseline(root, bootstrap=True)
    assert bool(baseline.snapshot.errors) is (state != "absent")
    assert save_batch(root, baseline, creates()).can_save is (state == "absent")


@pytest.mark.parametrize("change", ["lost-ledger", "memory", "unchanged"])
def test_inspected_historical_reservations_cannot_disappear(tmp_path, change):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    any_yaml.replace(root / "flow/f.yml", {"kind": "flow", "id": "f", "area": "work"})

    retain_loss(root, "global", {"kind": "term", "id": "former", "area": "work"})
    retain_loss(
        root,
        "qualified",
        {"kind": "flow", "id": "f", "area": "work", "steps": [{"id": "old", "does": "Old."}]},
        {"kind": "flow", "id": "f", "area": "work"},
    )
    baseline = read_baseline(root)
    assert not baseline.snapshot.errors
    if change == "lost-ledger":
        (root / "history/events/global.yml").unlink()
        (root / "history/events/qualified.yml").unlink()
        for path in (root / "history/content").glob("*.yml"):
            path.unlink()
    elif change == "memory":
        baseline.snapshot.reserved_ids |= {"ghost"}
        baseline.snapshot.allocated_ids |= {("flow/f#steps", "extra")}
    before = contents(tmp_path)
    result = save_batch(root, baseline, edit(baseline.snapshot, 3))
    if change == "unchanged":
        assert result.can_save
        assert result.snapshot is not None and "former" in result.snapshot.reserved_ids
        assert ("flow/f#steps", "old") in result.snapshot.allocated_ids
    else:
        assert result.snapshot is None and any(f.check == ("R1" if change == "lost-ledger" else "R2") for f in result.findings)
        assert contents(tmp_path) == before


def test_inline_projection_introducing_a_step_matches_saved_identity_state(tmp_path):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    any_yaml.replace(root / "flow/f.yml", {"kind": "flow", "id": "f", "area": "work"})
    any_yaml.replace(
        root / "decision/policy.yml",
        {
            "kind": "decision",
            "id": "policy",
            "area": "work",
            "options": [{"id": "keep", "sets": {"flow/f": {"steps": [{"id": "work", "does": "Work."}]}}}],
        },
    )
    write_answer((root / "decision/policy.yml").parent.parent, "decision/policy", "keep")
    baseline = read_baseline(root)
    batch: Value = {
        "members": [{"address": "area/work", "patch": {"says": "Updated."}}],
        "inspection": {"targets": [{"address": "area/work", "seen": fingerprint(baseline.snapshot.entries["area/work"].data)}]},
    }
    preview = preview_batch(baseline.snapshot, batch)
    saved = save_batch(root, baseline, batch)
    assert preview.snapshot is not None and saved.snapshot is not None
    assert ("flow/f#steps", "work") in preview.snapshot.allocated_ids
    assert same_projection(preview.snapshot, saved.snapshot)


@pytest.mark.parametrize("carry_ids", [False, True])
@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_separate_cli_calls_require_the_previewed_ids(tmp_path, capsys, layout, *, carry_ids):
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    any_yaml.replace(root / "flow/f.yml", {"kind": "flow", "id": "f", "area": "work"})
    baseline = read_baseline(root)
    step: dict[str, Value] = {"does": "New."}
    batch: Value = {
        "members": [{"address": "flow/f", "patch": {"steps": [step]}}],
        "inspection": {"targets": [{"address": "flow/f", "seen": fingerprint(baseline.snapshot.entries["flow/f"].data)}]},
    }
    path = tmp_path / "batch.yml"
    any_yaml.replace(path, batch)
    assert run(["put", str(root), "--preview", "--file", str(path)]) == 0
    displayed = Record(cast("dict[str, Value]", any_yaml.load_plain(capsys.readouterr().out.split("# candidate\n")[1])))
    identity = displayed.child("entries").child("flow/f").records("steps")[0].text("id")
    assert identity
    any_yaml.replace(
        root / "decision/reserve.yml",
        {
            "kind": "decision",
            "id": "reserve",
            "area": "work",
            "options": [{"id": "keep", "sets": {"flow/f": {"steps": [{"id": identity, "does": "Other."}]}}}],
        },
    )
    if carry_ids:
        step["id"] = identity
        any_yaml.replace(path, batch)
    assert run(["put", str(root), "--file", str(path)]) == (0 if carry_ids else 3)
    output = capsys.readouterr().out
    if carry_ids:
        assert read_baseline(root).snapshot.entries["flow/f"].records("steps")[0].text("id") == identity
    else:
        assert "R2" in output
        assert not read_baseline(root).snapshot.entries["flow/f"].records("steps")


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("surface", ["api-inline", "api-explicit", "cli-inline"])
@pytest.mark.parametrize("changed", [False, True])
def test_locked_read_preserves_inspected_reviewed_meaning(tmp_path, monkeypatch, capsys, layout, surface, *, changed):
    """A candidate rewrite at lock acquisition cannot replace a reviewed prescription."""
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    policy = {
        "kind": "decision",
        "id": "policy",
        "area": "work",
        "options": [{"id": "keep", "sets": {"parameter/duration": {"value": 5}}}],
    }
    any_yaml.replace(root / "decision/policy.yml", policy)
    write_answer(root, "decision/policy", "keep")
    any_yaml.replace(root / "parameter/other.yml", {"kind": "parameter", "id": "other", "area": "work", "value": 5})
    baseline = read_baseline(root)
    if surface == "api-explicit":
        baseline.snapshot.answers = reviewed_history(baseline.snapshot)
    batch: Value = {
        "members": [{"address": "area/work", "patch": {"says": "Updated."}}],
        "inspection": {"targets": [{"address": "area/work", "seen": fingerprint(baseline.snapshot.entries["area/work"].data)}]},
    }
    assert preview_batch(baseline.snapshot, batch).can_save
    original = writer.acquire
    state = []

    def acquire(*args):
        if changed:
            any_yaml.replace(
                root / "decision/policy.yml", {**policy, "options": [{"id": "keep", "sets": {"parameter/duration": {"value": 2}}}]}
            )
        else:
            any_yaml.replace(root / "parameter/other.yml", {"kind": "parameter", "id": "other", "area": "work", "value": 7})
        state.append(contents(root))
        return original(*args)

    monkeypatch.setattr(writer, "acquire", acquire)
    if surface.startswith("api"):
        assert save_batch(root, baseline, batch).can_save
    else:
        path = tmp_path / "batch.yml"
        any_yaml.replace(path, batch)
        assert run(["put", str(root), "--file", str(path)]) == 0
        capsys.readouterr()
    if not changed:
        assert read_baseline(root).snapshot.entries["parameter/other"].value("value") == 7
    assert read_baseline(root).snapshot.entries["parameter/duration"].value("value") == 5


@pytest.mark.parametrize("pending", [False, True])
def test_writer_refuses_hypothetical_reviewed_projection_state(tmp_path, *, pending):
    """ogy-108i: isolated reviewed projections are not storage evidence."""
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    baseline.snapshot.answers = (
        () if not pending else (EffectiveAnswer("pending", "decision/policy", Record({"id": "keep", "sets": {}}), effective=False),)
    )
    baseline.snapshot.hypothetical = True
    before = contents(root)
    result = save_batch(root, baseline, edit(baseline.snapshot, 3))
    assert not result.can_save and any("hypothetical" in finding.text for finding in result.findings)
    assert contents(root) == before
