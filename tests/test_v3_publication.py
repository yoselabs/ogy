"""Publication obstruction and restoration failures (ogy-108i)."""

import errno
import os
from pathlib import Path

import pytest
from tests.test_v3_history import event
from tests.test_v3_writer import contents, creates, edit

from ogy.v3 import publication, writer
from ogy.v3.inspections import fingerprint
from ogy.v3.model import record_data
from ogy.v3.publication import publish
from ogy.v3.snapshot import load
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch
lazy from ogy.v3.model import Value


def exception_leaves(error):
    if isinstance(error, BaseExceptionGroup):
        return [leaf for member in error.exceptions for leaf in exception_leaves(member)]
    return [error]


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("existing", [False, True])
@pytest.mark.parametrize("persistent", [False, True])
@pytest.mark.parametrize("first_failure", ["cleanup", "verification"])
def test_witness_cleanup_retries_owned_directories_and_preserves_original_failure(
    tmp_path, monkeypatch, layout, existing, persistent, *, first_failure
):
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    if existing:
        baseline = read_baseline(root)
        ref = fingerprint(record_data(baseline.snapshot.entries["area/work"]))
        seed = event("put", {"area/work": ref}, {"area/work": ref})
        assert save_batch(root, baseline, {"members": [], "inspection": {}}, events={"seed": seed}).can_save
        (root / "history/content").mkdir()
    baseline = read_baseline(root)
    five = record_data(baseline.snapshot.entries["parameter/duration"])
    transition = event("put", {"parameter/duration": fingerprint(five)}, {"parameter/duration": fingerprint({**five, "value": 3})})
    before = contents(tmp_path)
    original, failures = os.unlink, []
    fault = OSError(errno.EIO, "injected witness removal failure")
    verification_fault = RuntimeError("injected final verification failure")
    original_read, original_cleanup = publication.load_locked, publication.tempfile.TemporaryDirectory.cleanup
    attempts = {}
    failed_directories = set()

    def cleanup(temporary):
        if Path(temporary.name).name.startswith(".ogy-v3-owned-"):
            attempts[temporary.name] = attempts.get(temporary.name, 0) + 1
        try:
            return original_cleanup(temporary)
        except OSError:
            failed_directories.add(temporary.name)
            raise

    def verify(path, *args, **kwargs):
        snapshot = original_read(path, *args, **kwargs)
        if path == root:
            raise verification_fault
        return snapshot

    def unlink(path, *args, **kwargs):
        if Path(path).name == "0.tmp" and (persistent or not failures):
            failures.append(True)
            raise fault
        return original(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(os, "unlink", unlink)
        patch.setattr(publication.tempfile.TemporaryDirectory, "cleanup", cleanup)
        if first_failure == "verification":
            patch.setattr(publication, "load_locked", verify)
        # Match the contract without fixing the topology of independently failing cleanups.
        with pytest.raises(Exception, match=r"injected .*failure|publication failed|could not remove private") as caught:
            save_batch(root, baseline, edit(baseline.snapshot, 3), events={"changed": transition})
    original_fault = fault if first_failure == "cleanup" else verification_fault
    assert any(leaf is original_fault for leaf in exception_leaves(caught.value))
    if persistent:
        assert isinstance(caught.value, BaseExceptionGroup) and len(failures) >= 2
        assert failed_directories and all(attempts[name] == 2 for name in failed_directories)
        assert all(count <= 2 for count in attempts.values())
    else:
        assert contents(tmp_path) == before
        assert caught.value is original_fault and max(attempts.values()) == 2


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_file_ancestor_refuses_before_any_publication(tmp_path, monkeypatch, layout):
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    (root / "term").write_text("An ordinary file.", encoding="utf-8")
    baseline = read_baseline(root)
    batch = edit(baseline.snapshot, 3)
    assert isinstance(batch, dict) and isinstance(batch["members"], list) and isinstance(batch["inspection"], dict)
    batch["members"].append({"address": "term/new", "create": {"area": "work"}})
    batch["inspection"]["absent"] = ["term/new"]
    before = contents(tmp_path)
    original = writer.any_yaml.replace
    published = []

    def observe(path, value):
        if path.is_relative_to(root) or path == root.parent / "base.yml":
            published.append(path)
        original(path, value)

    monkeypatch.setattr(writer.any_yaml, "replace", observe)
    try:
        result = save_batch(root, baseline, batch)
    except OSError:
        pass
    else:
        assert not result.can_save
    assert published == []
    assert contents(tmp_path) == before
    assert load(root).entries["parameter/duration"].value("value") == 5


@pytest.mark.parametrize("order", [False, True])
def test_rollback_restores_independent_paths_after_one_restore_fails(tmp_path, monkeypatch, *, order):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    before = contents(tmp_path)
    changes: dict[Path, Value] = {root / "area/work.yml": {"changed": True}, root / "parameter/duration.yml": {"changed": True}}
    if order:
        changes = dict(reversed(list(changes.items())))
    original = publication.atomic_write_bytes

    def restore(path, content):
        if path == root / "area/work.yml":
            message = "injected restoration failure"
            raise OSError(message)
        original(path, content)

    def fail():
        message = "injected publication failure"
        raise RuntimeError(message)

    monkeypatch.setattr(publication, "atomic_write_bytes", restore)
    with pytest.RaisesGroup(RuntimeError, OSError):
        publish(root, changes, set(), fail)
    assert contents(tmp_path)["entries/parameter/duration.yml"] == before["entries/parameter/duration.yml"]


def test_staging_stays_outside_entries_even_when_tmpdir_is_inside(tmp_path, monkeypatch):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    monkeypatch.setenv("TMPDIR", str(root))
    monkeypatch.setattr(publication.tempfile, "tempdir", str(root))
    original = publication.tempfile.TemporaryDirectory
    staged = []

    def observe(*args, **kwargs):
        directory = original(*args, **kwargs)
        staged.append(Path(directory.name))
        return directory

    monkeypatch.setattr(publication.tempfile, "TemporaryDirectory", observe)
    assert save_batch(root, baseline, edit(baseline.snapshot, 3)).can_save
    assert staged and all(not path.is_relative_to(root) for path in staged)
    assert all(not path.exists() for path in staged)


def test_rollback_does_not_unlink_a_destination_that_could_not_exist(tmp_path, monkeypatch):
    root = tmp_path / "entries"
    root.mkdir()
    (root / "term").write_text("Not a directory.", encoding="utf-8")
    calls = []
    original = Path.unlink

    def observe(path, *args, **kwargs):
        calls.append(path)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", observe)
    publication.restore_path(root / "term/new.yml", None)
    assert calls == []


def test_direct_base_with_read_only_parent_remains_writable(tmp_path):
    parent = tmp_path / "parent"
    root = parent / "facts"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    parent.chmod(0o500)
    try:
        assert save_batch(root, baseline, edit(baseline.snapshot, 3)).can_save
    finally:
        parent.chmod(0o700)
