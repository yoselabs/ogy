"""One document root, conservative legacy refusal and old journal protection (ogy-psjy7)."""

import os
from multiprocessing import get_context
from pathlib import Path

import pytest
from tests.test_v3_history import event
from tests.test_v3_publication_layout import area_batch
from tests.test_v3_writer import contents

from ogy.v3 import publication, writer
from ogy.v3.cli import run
from ogy.v3.inspections import fingerprint
from ogy.v3.snapshot import load
from ogy.v3.storage import read_baseline
from ogy.v3.storage_lock import established_lock_path, lock_path
from ogy.v3.writer import save_batch
lazy from ogy.v3.model import Value


def test_base_and_document_root_are_aliases(tmp_path):
    base = tmp_path / "facts"
    batch = area_batch(tmp_path / "batch.yml", "work")
    assert run(["put", str(base), "--file", str(batch)]) == 0
    root = base / "entries"
    assert (root / "area/work.yml").is_file()
    assert (base / "base.yml").is_file()
    assert lock_path(base) == lock_path(root)
    for spelling in (base, root, Path(str(root) + "/")):
        snapshot = load(spelling)
        assert not snapshot.errors
        assert snapshot.storage_root == root
        assert "area/work" in snapshot.entries


def metadata_image(base):
    return {
        str(path.relative_to(base)): (metadata.st_ino, metadata.st_size, metadata.st_mtime_ns, metadata.st_mode)
        for path in (base, *base.rglob("*"))
        if (metadata := path.lstat())
    }


@pytest.mark.parametrize("shape", ["direct", "markerless", "history", "envelope", "unrelated", "fifo", "symlink", "huge"])
@pytest.mark.parametrize("operation", ["show", "check", "put"])
def test_legacy_refusal_preserves_files_without_opening_them(tmp_path, monkeypatch, capsys, shape, operation):
    base = tmp_path / "facts"
    base.mkdir()
    trigger = base / "base.yml" if shape in {"direct", "envelope", "fifo", "symlink", "huge"} else base / "area"
    if shape == "fifo":
        os.mkfifo(trigger)
    elif shape == "symlink":
        trigger.symlink_to(tmp_path / "missing")
    elif shape == "huge":
        with trigger.open("wb") as stream:
            stream.truncate(1024 * 1024 + 1)
    elif shape in {"direct", "envelope"}:
        trigger.write_text("format: ogy-v3\nconstitution: area/work\n")
    elif shape == "history":
        trigger = base / "history"
        trigger.mkdir()
    else:
        trigger.mkdir()
    if shape in {"direct", "markerless"}:
        (base / "area").mkdir(exist_ok=True)
        (base / "area/work.yml").write_text("kind: area\nid: work\narea: work\nsays: Work.\n")
    batch = area_batch(tmp_path / "batch.yml", "side")
    before = metadata_image(base)
    opening = Path.open

    def guarded(path, *args, **kwargs):
        assert not path.is_relative_to(base), f"legacy probe opened {path}"
        return opening(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded)
    args = [operation, str(base)] if operation != "show" else ["show", "area/work", str(base)]
    if operation == "put":
        args.extend(["--file", str(batch)])
    assert run(args) == 3
    output = capsys.readouterr().out
    assert str(base / "entries") in output
    assert "move" in output or "create" in output
    if shape in {"unrelated", "markerless"}:
        assert str(base / "area") in output
    assert metadata_image(base) == before
    assert not (base / "entries").exists()


@pytest.mark.parametrize("operation", ["show", "check", "put"])
def test_old_direct_undo_is_never_replayed(tmp_path, monkeypatch, capsys, operation):
    base = tmp_path / "facts"
    base.mkdir()
    home = tmp_path / "locks"
    home.mkdir(mode=0o700)
    monkeypatch.setenv("OGY_V3_LOCK_HOME", str(home))
    journal = established_lock_path(base).with_suffix(".undo")
    journal.write_bytes(b"old absolute undo paths must never be decoded")
    batch = area_batch(tmp_path / "batch.yml", "work")
    args = [operation, str(base)] if operation != "show" else ["show", "area/work", str(base)]
    if operation == "put":
        args.extend(["--file", str(batch)])
    assert run(args) == 3
    assert "previous ogy binary" in capsys.readouterr().out
    assert journal.read_bytes() == b"old absolute undo paths must never be decoded"
    assert contents(base) == {}


@pytest.mark.parametrize("suffix", ["entries/entries", "entries/entries/entries"])
def test_reserved_base_name_refused(tmp_path, capsys, suffix):
    batch = area_batch(tmp_path / "batch.yml", "work")
    assert run(["put", str(tmp_path / suffix), "--file", str(batch)]) == 3
    assert "reserved" in capsys.readouterr().out
    assert not (tmp_path / "entries").exists()


@pytest.mark.parametrize("alias_target", ["base", "root"])
def test_symlink_alias_resolves_before_locking(tmp_path, alias_target):
    base = tmp_path / "facts"
    batch = area_batch(tmp_path / "batch.yml", "work")
    assert run(["put", str(base), "--file", str(batch)]) == 0
    root = base / "entries"
    alias = tmp_path / "alias"
    alias.symlink_to(base if alias_target == "base" else root, target_is_directory=True)
    assert lock_path(alias) == lock_path(root)
    assert load(alias).storage_root == root
    assert load(alias).entries == load(root).entries


def paused_first_put(root, batch, connection):
    original = writer.publish

    def publishing(*args, **kwargs):
        connection.send("locked")
        assert connection.poll(20)
        connection.recv()
        return original(*args, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(writer, "publish", publishing)
        connection.send(run(["put", str(root), "--file", str(batch)]))
    connection.close()


@pytest.mark.parametrize("first_spelling", ["base", "root"])
def test_opposite_first_put_spellings_exclude_each_other(tmp_path, first_spelling):
    base = tmp_path / "facts"
    root = base / "entries"
    batch = area_batch(tmp_path / "batch.yml", "work")
    first, other = (base, root) if first_spelling == "base" else (root, base)
    context = get_context("spawn")
    parent, child = context.Pipe()
    process = context.Process(target=paused_first_put, args=(first, batch, child))
    try:
        process.start()
        child.close()
        assert parent.poll(20) and parent.recv() == "locked"
        assert run(["put", str(other), "--file", str(batch)]) == 3
        parent.send("continue")
        assert parent.poll(20) and parent.recv() == 0
        process.join(20)
        assert process.exitcode == 0
    finally:
        if process.is_alive():
            process.kill()
        process.join(20)
        parent.close()
        child.close()
    assert load(base).entries == load(root).entries
    assert "area/work" in load(root).entries


def history_first_save(root, *, interrupt):
    old: Value = {"kind": "parameter", "id": "duration", "area": "work", "value": 5}
    ref = fingerprint(old)
    transition = event("remove", {"parameter/duration": ref}, {"parameter/duration": None})
    retain = publication.retain_undo

    def stopping(*args, **kwargs):
        retain(*args, **kwargs)
        os._exit(73)

    with pytest.MonkeyPatch.context() as patch:
        if interrupt:
            patch.setattr(publication, "retain_undo", stopping)
        result = save_batch(root, read_baseline(root, bootstrap=True), {"members": []}, events={"retired": transition}, content={ref: old})
        assert result.can_save, result.findings


@pytest.mark.parametrize("first_spelling", ["base", "root"])
def test_history_only_first_save_recovers_through_other_alias(tmp_path, first_spelling):
    base = tmp_path / "facts"
    root = base / "entries"
    first, other = (base, root) if first_spelling == "base" else (root, base)
    context = get_context("spawn")
    process = context.Process(target=history_first_save, args=(first,), kwargs={"interrupt": True})
    try:
        process.start()
        process.join(20)
        assert process.exitcode == 73
    finally:
        if process.is_alive():
            process.kill()
        process.join(20)
    journal = established_lock_path(root).with_suffix(".undo")
    assert journal.is_file()
    recovered = load(other, bootstrap=True)
    assert not recovered.errors
    assert not recovered.entries and not recovered.history.events
    assert not journal.exists() and not (base / "base.yml").exists()
    history_first_save(other, interrupt=False)
    assert "retired" in load(first).history.events
    assert load(first).history == load(other).history
    assert not (base / "base.yml").exists()
