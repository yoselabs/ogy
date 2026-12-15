"""Working-copy consistency and process-independent writer exclusion (ogy-108i)."""

import os
import pwd
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from multiprocessing import get_context
from pathlib import Path
from threading import Event
from types import SimpleNamespace

import any_yaml
import pytest
from tests.test_v3_writer import creates, edit

from ogy.v3 import publication, publication_recovery, storage_lock, writer
from ogy.v3.cli import run
from ogy.v3.inspections import fingerprint
from ogy.v3.snapshot import load
from ogy.v3.storage import read_baseline
from ogy.v3.storage_lock import lock_path
from ogy.v3.writer import save_batch


def writer_process(root, temporary, connection, *, pause):
    os.environ["TMPDIR"] = str(temporary)
    tempfile.tempdir = None
    baseline = read_baseline(root)
    connection.send("ready")
    connection.recv()
    original = writer.publish

    def publish(*args, **kwargs):
        if pause:
            connection.send("publishing")
            connection.recv()
        return original(*args, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(writer, "publish", publish)
        result = save_batch(root, baseline, edit(baseline.snapshot, 3 if pause else 4))
        connection.send({"saved": result.can_save})
    connection.close()


def receive(connection):
    assert connection.poll(20)
    return connection.recv()


def nested_publication(root, batch, connection, concurrent):
    retain, acquire = publication.retain_undo, storage_lock.acquire
    locks = []

    def locking(*args, **kwargs):
        locks.append(str(args[0]))
        return acquire(*args, **kwargs)

    def retaining(*args, **kwargs):
        retain(*args, **kwargs)
        connection.send(("retained", locks))
        if not concurrent:
            os._exit(73)
        connection.recv()
        message = "injected nested publication failure"
        raise ValueError(message)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(storage_lock, "acquire", locking)
        patch.setattr(writer, "acquire", locking)
        patch.setattr(publication, "retain_undo", retaining)
        try:
            code = run(["put", str(root), "--file", str(batch)])
        except BaseExceptionGroup as error:
            connection.send(("refused-rollback", str(error)))
            return
    connection.send(("finished", code, locks))


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("directory", ["parameter", "notes/deeper"])
@pytest.mark.parametrize("concurrent", [False, True])
@pytest.mark.parametrize("marked", [False, True])
def test_nested_publication_cannot_recover_or_roll_back_an_acknowledged_entry(tmp_path, *, layout, directory, concurrent, marked):
    """ogy-fb2wl Astra 1: a second base is refused before locking or retaining undo."""
    root = tmp_path / "project" / layout
    nested = root / directory
    journal = publication_recovery.journal_path(nested)
    batch = tmp_path / "initial.yml"
    any_yaml.replace(
        batch, {"members": [{"address": "area/work", "create": {"area": "work", "says": "Work."}}], "inspection": {"absent": ["area/work"]}}
    )
    assert run(["put", str(root), "--file", str(batch)]) == 0
    if not marked:
        storage_lock.base_path(root).unlink()
    context = get_context("spawn")
    parent, child = context.Pipe()
    process = context.Process(target=nested_publication, args=(nested, batch, child, concurrent))
    try:
        process.start()
        child.close()
        outcome = receive(parent)
        address = "parameter/base"
        any_yaml.replace(
            batch, {"members": [{"address": address, "create": {"area": "work", "value": 417}}], "inspection": {"absent": [address]}}
        )
        assert run(["put", str(root), "--file", str(batch)]) == 0
        if outcome[0] == "retained":
            if concurrent:
                parent.send("rollback")
                receive(parent)
            process.join(20)
            run(["check", str(nested)])
        assert load(root).entries[address].value("value") == 417
        if marked:
            assert outcome == ("finished", 3, [])
            assert not journal.exists()
        else:
            assert outcome[0] == "retained"
            assert journal.exists()
        assert run(["check", str(nested)]) == 3
    finally:
        if process.is_alive():
            process.kill()
        process.join(20)
        parent.close()
        child.close()
        journal.unlink(missing_ok=True)


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("command", ["check", "put"])
@pytest.mark.parametrize("directory", ["notes", "."])
def test_containing_base_is_refused_before_lock_or_write(tmp_path, monkeypatch, capsys, *, layout, command, directory):
    """ogy-fb2wl Astra 1: an existing base also excludes a new enclosing working copy."""
    root = tmp_path / "container"
    nested = root / directory / layout
    assert save_batch(nested, read_baseline(nested, bootstrap=True), creates()).can_save
    batch = tmp_path / "batch.yml"
    any_yaml.replace(batch, creates())
    locks = []
    original = storage_lock.acquire

    def acquire(*args, **kwargs):
        locks.append(args[0])
        return original(*args, **kwargs)

    monkeypatch.setattr(storage_lock, "acquire", acquire)
    arguments = [command, str(root), *(["--file", str(batch)] if command == "put" else [])]
    assert run(arguments) == 3
    assert "nested base" in capsys.readouterr().out
    assert not locks
    assert (root / "base.yml").exists() == (directory == "." and layout == "entries")


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_base_identity_never_reads_format_outside_selected_repository(repo, monkeypatch, layout):
    """ogy-fb2wl Astra 1: ownership discovery preserves the repository's read boundary."""
    outside = repo.with_name(repo.name + "-outside")
    root = outside / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    alias = repo / "alias"
    alias.symlink_to(root, target_is_directory=True)
    reads = []
    original = Path.read_text

    def read(path, *args, **kwargs):
        if path.is_relative_to(outside):
            reads.append(path)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read)
    snapshot = load(alias, repository=repo)
    assert snapshot.errors and "outside repository" in snapshot.errors[0].text
    assert not reads


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_processes_with_different_temporary_directories_cannot_lose_an_edit(tmp_path, layout):
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    context = get_context("spawn")
    workers, connections = [], []
    try:
        for index in range(2):
            temporary = tmp_path / f"temporary-{index}"
            temporary.mkdir()
            parent, child = context.Pipe()
            process = context.Process(target=writer_process, args=(root, temporary, child), kwargs={"pause": index == 0})
            process.start()
            child.close()
            workers.append(process)
            connections.append(parent)
            assert receive(parent) == "ready"
        first, second = connections
        first.send("save")
        assert receive(first) == "publishing"
        second.send("save")
        second_result = receive(second)
        first.send("continue")
        first_result = receive(first)
        assert first_result["saved"] and not second_result["saved"]
    finally:
        for connection in connections:
            with suppress(OSError):
                connection.send("continue")
            connection.close()
        for process in workers:
            process.join(5)
            if process.is_alive():
                process.terminate()
                process.join(5)
    assert load(root).entries["parameter/duration"].value("value") == 3


def test_lock_location_ignores_process_temporary_directory(tmp_path, monkeypatch):
    root = tmp_path / "entries"
    monkeypatch.setattr(tempfile, "gettempdir", lambda: str(tmp_path / "one"))
    first = lock_path(root)
    monkeypatch.setattr(tempfile, "gettempdir", lambda: str(tmp_path / "two"))
    assert lock_path(root) == first


@pytest.mark.parametrize("symlink", [False, True])
def test_shared_lock_namespace_refuses_unprotected_or_symlinked_directories(tmp_path, monkeypatch, *, symlink):
    metadata = tmp_path / "metadata"
    if symlink:
        actual = tmp_path / "actual"
        actual.mkdir()
        metadata.symlink_to(actual, target_is_directory=True)
    else:
        metadata.mkdir()
        metadata.chmod(0o777)
    monkeypatch.setattr(storage_lock, "lock_path", lambda root: metadata / "base.lock")
    with pytest.raises(OSError, match="owned and protected"):
        storage_lock.acquire(tmp_path / "entries", "test")
    assert not (metadata / "base.lock").exists()


@pytest.mark.parametrize("rollback", [False, True])
def test_working_reads_are_busy_during_publication_and_rollback(tmp_path, monkeypatch, capsys, *, rollback):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    any_yaml.replace(root / "parameter/other.yml", {"kind": "parameter", "id": "other", "area": "work", "value": 5})
    baseline = read_baseline(root)
    batch = edit(baseline.snapshot, 3)
    assert isinstance(batch, dict)
    members, inspection = batch["members"], batch["inspection"]
    assert isinstance(members, list) and isinstance(inspection, dict)
    targets = inspection["targets"]
    assert isinstance(targets, list)
    members.append({"address": "parameter/other", "patch": {"value": 3}})
    targets.append({"address": "parameter/other", "seen": fingerprint(baseline.snapshot.entries["parameter/other"].data)})
    paused, resume = Event(), Event()
    original_write = writer.any_yaml.replace
    original_restore = publication_recovery.atomic_write_bytes

    def replace(path, value):
        original_write(path, value)
        if path == root / "parameter/duration.yml" and not rollback:
            paused.set()
            assert resume.wait(10)
        if rollback and path == root / "parameter/other.yml":
            message = "injected publication failure"
            raise OSError(message)

    def restore(path, content):
        original_restore(path, content)
        if path.is_relative_to(root / "parameter") and not paused.is_set():
            paused.set()
            assert resume.wait(10)

    monkeypatch.setattr(writer.any_yaml, "replace", replace)
    monkeypatch.setattr(publication_recovery, "atomic_write_bytes", restore)
    with ThreadPoolExecutor(max_workers=1) as pool:
        saving = pool.submit(save_batch, root, baseline, batch)
        try:
            assert paused.wait(10)
            with pytest.raises(OSError, match="busy"):
                load(root)
            with pytest.raises(OSError, match="busy"):
                read_baseline(root)
            assert run(["check", str(root)]) == 3
            output = capsys.readouterr().out
            assert "busy" in output and "Integrity corrupt" not in output
        finally:
            resume.set()
        if rollback:
            with pytest.raises(OSError, match="injected"):
                saving.result(timeout=10)
        else:
            assert saving.result(timeout=10).can_save
    assert load(root).entries["parameter/duration"].value("value") == (5 if rollback else 3)
    assert load(root).entries["parameter/other"].value("value") == (5 if rollback else 3)


def test_users_have_independent_private_namespaces(tmp_path, monkeypatch):
    """ogy-108i finding 15: independently owned homes never share lock metadata."""
    root = tmp_path / "entries"
    paths = []
    for name in ("first", "second"):
        home = tmp_path / name
        home.mkdir(mode=0o700)
        monkeypatch.setattr(pwd, "getpwuid", lambda uid, home=home: SimpleNamespace(pw_dir=str(home)))
        monkeypatch.setenv("HOME", str(tmp_path / "ignored-home"))
        monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "ignored-runtime"))
        path = lock_path(root)
        assert path.is_relative_to(home)
        with storage_lock.acquire(root, "independent user"):
            assert path.parent.stat().st_mode & 0o777 == 0o700
        paths.append(path)
    assert paths[0] != paths[1]


def test_lock_namespace_refuses_readable_metadata(tmp_path, monkeypatch):
    """ogy-108i: existing lock directories must retain private 0700 permissions."""
    directory = tmp_path / "metadata"
    directory.mkdir(mode=0o755)
    monkeypatch.setattr(storage_lock, "lock_path", lambda root: directory / "base.lock")
    with pytest.raises(OSError, match="owned and protected"):
        storage_lock.acquire(tmp_path / "entries", "test")


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_symlink_parent_spelling_reads_the_base_it_locks_during_publication(tmp_path, monkeypatch, layout):
    """ogy-qalc: a symlink followed by .. cannot recover another base's active undo."""
    project, other = tmp_path / "project", tmp_path / "other"
    (other / "subdir").mkdir(parents=True)
    project.mkdir()
    (project / "link").symlink_to(other / "subdir", target_is_directory=True)
    actual, lexical = other / layout, project / layout
    spelling = project / "link" / ".." / layout
    for root in (actual, lexical):
        assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(lexical)
    assert save_batch(lexical, baseline, edit(baseline.snapshot, 417)).can_save
    baseline = read_baseline(lexical)
    paused, resume = Event(), Event()
    verify = writer.reload_candidate

    def verifying(root, *args, **kwargs):
        if root == lexical:
            paused.set()
            assert resume.wait(20)
        return verify(root, *args, **kwargs)

    monkeypatch.setattr(writer, "reload_candidate", verifying)
    with ThreadPoolExecutor(max_workers=1) as pool:
        saving = pool.submit(save_batch, lexical, baseline, edit(baseline.snapshot, 3))
        try:
            assert paused.wait(20)
            observed = read_baseline(spelling)
            assert not observed.snapshot.errors
            assert observed.root == actual
            assert observed.snapshot.entries["parameter/duration"].value("value") == 5
            assert load(spelling).entries["parameter/duration"].value("value") == 5
        finally:
            resume.set()
        assert saving.result(timeout=20).can_save
    assert load(lexical).entries["parameter/duration"].value("value") == 3
