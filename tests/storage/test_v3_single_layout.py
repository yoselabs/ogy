"""One document root, conservative legacy refusal and old journal protection (ogy-psjy7)."""

import asyncio
import os
from multiprocessing import get_context
from pathlib import Path

import pytest
from tests.conftest import init_repo
from tests.events.test_v3_history import event
from tests.mcp_calls import refused
from tests.write.test_v3_publication_layout import area_batch
from tests.write.test_v3_writer import contents

from ogy.adapters.cli import run
from ogy.adapters.mcp_server import build_v3
from ogy.review.inspections import fingerprint
from ogy.storage.snapshot import load
from ogy.storage.storage import read_baseline
from ogy.storage.storage_lock import established_lock_path, lock_path, working_root
from ogy.write import publication, writer
from ogy.write.writer import save_batch
lazy from ogy.entries.model import Value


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
    output = capsys.readouterr().err
    assert str(base / "entries") in output
    assert "move" in output or "create" in output
    if shape in {"unrelated", "markerless"}:
        assert str(base / "area") in output
        assert "move them and their history" in output
        assert "all history, verified, old writers stopped first" in output
    if shape == "history":
        assert str(base / "history") in output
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
    assert "previous ogy binary" in capsys.readouterr().err
    assert journal.read_bytes() == b"old absolute undo paths must never be decoded"
    assert contents(base) == {}


@pytest.mark.parametrize("suffix", ["entries/entries", "entries/entries/entries"])
def test_reserved_base_name_refused(tmp_path, capsys, suffix):
    batch = area_batch(tmp_path / "batch.yml", "work")
    assert run(["put", str(tmp_path / suffix), "--file", str(batch)]) == 3
    assert "reserved" in capsys.readouterr().err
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


def history_first_save(root, *, interrupt, history_event="retired"):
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
        result = save_batch(
            root, read_baseline(root, bootstrap=True), {"members": []}, events={history_event: transition}, content={ref: old}
        )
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


@pytest.mark.parametrize("shape", ["format", "utf8", "fifo", "symlink", "huge", "bool", "deep"])
def test_bootstrap_never_opens_unrelated_sibling_files(tmp_path, monkeypatch, shape):
    """ogy-psjy7: Given hostile configuration beside R, bootstrap neither reads nor classifies it."""
    base = tmp_path / "facts"
    config = base / "config/base.yml"
    config.parent.mkdir(parents=True)
    if shape == "fifo":
        os.mkfifo(config)
    elif shape == "symlink":
        config.symlink_to(tmp_path / "absent")
    else:
        config.write_bytes(
            {
                "format": b"format: svg\n",
                "utf8": b"\xff",
                "huge": b"#" + b"x" * 3_000_000,
                "bool": b"build: !!bool invalid\n",
                "deep": b"build: " + b"[" * 1200 + b"]" * 1200,
            }[shape]
        )
    opening = Path.open

    def guarded(path, *args, **kwargs):
        assert not path.is_relative_to(config.parent), f"overlap probe opened {path}"
        return opening(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded)
    batch = area_batch(tmp_path / "work.yml", "work")
    assert run(["put", str(base / "entries"), "--file", str(batch)]) == 0
    assert "area/work" in load(base).entries


@pytest.mark.parametrize("reverse", [False, True])
def test_disjoint_sibling_document_roots_succeed_in_both_orders(tmp_path, reverse):
    roots = [tmp_path / "facts/notes/entries", tmp_path / "facts/entries"]
    for index, root in enumerate(reversed(roots) if reverse else roots):
        batch = area_batch(tmp_path / f"batch{index}.yml", f"work{index}")
        assert run(["put", str(root), "--file", str(batch)]) == 0
    assert all(not load(root).errors for root in roots)


def test_history_only_parent_refuses_nested_put_without_changing_parent(tmp_path, capsys):
    base = tmp_path / "facts"
    history_first_save(base, interrupt=False)
    assert run(["check", str(base / "entries")]) == 0
    before = contents(base)
    batch = area_batch(tmp_path / "work.yml", "work")
    assert run(["put", str(base / "entries/notes"), "--file", str(batch)]) == 3
    output = capsys.readouterr().err
    assert str(base / "entries") in output and "nested" in output
    assert contents(base) == before
    assert run(["check", str(base)]) == 0
    assert run(["put", str(base), "--file", str(batch)]) == 0


@pytest.mark.parametrize("spelling", ["base.yml", "base.yml/entries", "base.yml/notes"])
def test_a_directory_named_like_the_parent_envelope_is_refused(tmp_path, capsys, spelling):
    """A history-only parent has no envelope yet; its envelope name is still not a base directory."""
    base = tmp_path / "facts"
    history_first_save(base, interrupt=False)
    before = contents(base)
    batch = area_batch(tmp_path / "work.yml", "work")
    assert run(["put", str(base / spelling), "--file", str(batch)]) == 3
    assert "envelope file" in capsys.readouterr().err
    assert contents(base) == before
    assert run(["check", str(base)]) == 0
    assert run(["put", str(base / "entries"), "--file", str(batch)]) == 0


def interrupted_first_put(base, batch):
    retain = publication.retain_undo

    def stopping(*args, **kwargs):
        retain(*args, **kwargs)
        os._exit(73)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(publication, "retain_undo", stopping)
        run(["put", str(base), "--file", str(batch)])


@pytest.mark.parametrize("local_locks", [False, True])
def test_sibling_put_does_not_preempt_pending_parent_recovery(tmp_path, monkeypatch, local_locks):
    base = tmp_path / "facts"
    if local_locks:
        locks = base / ".locks"
        locks.mkdir(parents=True, mode=0o700)
        monkeypatch.setenv("OGY_V3_LOCK_HOME", str(locks))
    batch = area_batch(tmp_path / "work.yml", "work")
    process = get_context("spawn").Process(target=interrupted_first_put, args=(base, batch))
    try:
        process.start()
        process.join(20)
        assert process.exitcode == 73
    finally:
        if process.is_alive():
            process.kill()
        process.join(20)
    journal = established_lock_path(base / "entries").with_suffix(".undo")
    assert journal.exists()
    assert run(["put", str(base / "notes"), "--file", str(batch)]) == 0
    recovered = load(base, bootstrap=True)
    assert not recovered.errors and not recovered.entries
    assert not journal.exists()
    assert run(["put", str(base), "--file", str(batch)]) == 0
    assert not load(base).errors and not load(base / "notes").errors


def test_entries_and_history_events_named_base_are_ordinary_documents(tmp_path):
    """ogy-psjy7: Names inside R never become envelope evidence for overlap."""
    root = tmp_path / "facts/entries"
    batch = area_batch(tmp_path / "base.json", "base")
    assert run(["put", str(root), "--file", str(batch)]) == 0
    history_first_save(root, interrupt=False, history_event="base")
    saved = load(root)
    assert not saved.errors and "area/base" in saved.entries and "base" in saved.history.events
    assert (root / "area/base.yml").is_file() and (root / "history/events/base.yml").is_file()
    before = contents(root / "history")
    assert run(["show", "area/base", str(root)]) == 0
    side = area_batch(tmp_path / "side.json", "side")
    assert run(["put", str(root), "--file", str(side)]) == 0
    assert contents(root / "history").items() >= before.items()


def test_repository_discovery_subdirectory_has_one_read_write_boundary(tmp_path, monkeypatch):
    home = init_repo(tmp_path)
    monkeypatch.chdir(home)
    area_batch(home / "work.json", "work")
    area_batch(home / "side.json", "side")
    assert run(["put", "facts/entries", "--file", "work.json"]) == 0
    assert run(["show", "area/work", ".", "--repo", "facts/entries"]) == 0
    assert run(["put", ".", "--repo", "facts/entries", "--file", "side.json"]) == 0
    assert set(load(home / "facts").entries) == {"area/work", "area/side"}


@pytest.mark.parametrize("top_is_entries", [False, True])
def test_http_entries_pin_agrees_for_read_and_write(tmp_path, top_is_entries):
    home = tmp_path / ("entries" if top_is_entries else "repository")
    home.mkdir()
    init_repo(home)
    root = home if top_is_entries else home / "facts/entries"
    root.mkdir(parents=True, exist_ok=True)
    batch = area_batch(root / "batch.json", "work")

    async def exercise():
        server = build_v3(root)
        for tool, args in [("show", {"view": "context"}), ("put", {"directory": ".", "file": str(batch)})]:
            if top_is_entries:
                assert "outside repository" in await refused(server, tool, args)
            else:
                result = await server.call_tool(tool, args)
                assert result.structured_content is not None
                assert result.structured_content["exit_code"] == 0

    asyncio.run(exercise())
    if not top_is_entries:
        assert "area/work" in load(root).entries


@pytest.mark.parametrize("shape", ["file", "fifo", "symlink"])
def test_overlap_walk_ignores_non_directory_entries_without_opening_files(tmp_path, monkeypatch, shape):
    """ogy-psjy7: Only real directories named entries reserve a descendant root."""
    root = tmp_path / "facts/entries"
    path = root / "history/content/entries"
    path.parent.mkdir(parents=True)
    if shape == "fifo":
        os.mkfifo(path)
    elif shape == "symlink":
        outside = tmp_path / "other/entries"
        outside.mkdir(parents=True)
        path.symlink_to(outside.parent, target_is_directory=True)
    else:
        path.write_bytes(b"\xff")

    def unopened(*args, **kwargs):
        pytest.fail("overlap checks must never open files")

    monkeypatch.setattr(Path, "open", unopened)
    assert working_root(root) == root
    nested = root / "history/events/notes/entries"
    nested.mkdir(parents=True)
    with pytest.raises(ValueError, match=f"nested base document root {nested}"):
        working_root(root)
