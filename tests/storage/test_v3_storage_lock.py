"""Working-copy consistency and process-independent writer exclusion (ogy-108i)."""

import os
import pwd
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, suppress
from multiprocessing import get_context
from pathlib import Path
from threading import Event
from types import SimpleNamespace

import any_yaml
import pytest
from tests.write.test_v3_writer import creates, edit

from ogy.adapters.cli import run
from ogy.review.inspections import fingerprint
from ogy.storage import publication_recovery, snapshot, storage_lock
from ogy.storage.snapshot import load
from ogy.storage.storage import read_baseline
from ogy.storage.storage_lock import lock_path
from ogy.write import publication, writer
from ogy.write.writer import save_batch


def hold_registration(path: Path, **kwargs):
    """Reserve registration through the primitive's bounded wait (ogy-5188b)."""
    return storage_lock.ProcessLock.acquire_exclusive(path, timeout=60, **kwargs)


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


def nested_publication(root, batch, connection):
    acquire = storage_lock.acquire
    locks = []

    def locking(*args, **kwargs):
        locks.append(str(args[0]))
        return acquire(*args, **kwargs)

    def retaining(*args, **kwargs):
        pytest.fail("overlapping roots must be refused before retaining undo")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(storage_lock, "acquire", locking)
        patch.setattr(writer, "acquire", locking)
        patch.setattr(publication, "retain_undo", retaining)
        code = run(["put", str(root), "--file", str(batch)])
    connection.send(("finished", code, locks))


@pytest.mark.parametrize("directory", ["parameter", "notes/deeper"])
@pytest.mark.parametrize("marked", [False, True])
def test_nested_publication_cannot_recover_or_roll_back_an_acknowledged_entry(tmp_path, *, directory, marked):
    """ogy-fb2wl Astra 1: a second base is refused before locking or retaining undo."""
    root = tmp_path / "project" / "entries"
    nested = root / directory
    journal = storage_lock.established_lock_path(nested / "entries").with_suffix(".undo")
    batch = tmp_path / "initial.yml"
    any_yaml.replace(
        batch, {"members": [{"address": "area/work", "create": {"area": "work", "says": "Work."}}], "inspection": {"absent": ["area/work"]}}
    )
    assert run(["put", str(root), "--file", str(batch)]) == 0
    if not marked:
        storage_lock.base_path(root).unlink()
    context = get_context("spawn")
    parent, child = context.Pipe()
    process = context.Process(target=nested_publication, args=(nested, batch, child))
    try:
        process.start()
        child.close()
        outcome = receive(parent)
        address = "parameter/base"
        any_yaml.replace(
            batch, {"members": [{"address": address, "create": {"area": "work", "value": 417}}], "inspection": {"absent": [address]}}
        )
        assert run(["put", str(root), "--file", str(batch)]) == 0
        with pytest.raises(ValueError, match="nested base"):
            publication_recovery.recover_publication(nested)
        assert load(root).entries[address].value("value") == 417
        assert outcome == ("finished", 3, [])
        assert not journal.exists()
        assert run(["check", str(nested)]) == 3
    finally:
        if process.is_alive():
            process.kill()
        process.join(20)
        parent.close()
        child.close()
        journal.unlink(missing_ok=True)


@pytest.mark.parametrize("command", ["check", "put"])
@pytest.mark.parametrize("side", ["ancestor", "descendant"])
def test_containing_base_is_refused_before_lock_or_write(tmp_path, monkeypatch, capsys, *, command, side):
    """ogy-psjy7: reserved directory names alone establish both sides of overlap."""
    outer = tmp_path / "container/entries"
    inner = outer / "notes/entries"
    inner.mkdir(parents=True)
    root, conflict = (inner, outer) if side == "ancestor" else (outer, inner)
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
    output = capsys.readouterr().err
    assert "nested base" in output and str(conflict) in output
    assert not locks
    assert not storage_lock.base_path(root).exists()


def test_base_identity_never_reads_format_outside_selected_repository(git_repo, monkeypatch):
    """ogy-fb2wl Astra 1: ownership discovery preserves the repository's read boundary."""
    outside = git_repo.with_name(git_repo.name + "-outside")
    root = outside / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    alias = git_repo / "alias"
    alias.symlink_to(root, target_is_directory=True)
    reads = []
    original = Path.read_text

    def read(path, *args, **kwargs):
        if path.is_relative_to(outside):
            reads.append(path)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read)
    snapshot = load(alias, repository=git_repo)
    assert snapshot.errors and "outside repository" in snapshot.errors[0].text
    assert not reads


def test_processes_with_different_temporary_directories_cannot_lose_an_edit(tmp_path):
    root = tmp_path / "entries"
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
    original_write = publication.atomic_replace_bytes
    original_restore = publication_recovery.atomic_write_stream

    def replace(path, value):
        original_write(path, value)
        if path == root / "parameter/duration.yml" and not rollback:
            paused.set()
            assert resume.wait(10)
        if rollback and path == root / "parameter/other.yml":
            message = "injected publication failure"
            raise OSError(message)

    def restore(path, content, **kwargs):
        original_restore(path, content, **kwargs)
        if path.is_relative_to(root / "parameter") and not paused.is_set():
            paused.set()
            assert resume.wait(10)

    monkeypatch.setattr(publication, "atomic_replace_bytes", replace)
    monkeypatch.setattr(publication_recovery, "atomic_write_stream", restore)
    with ThreadPoolExecutor(max_workers=1) as pool:
        saving = pool.submit(save_batch, root, baseline, batch)
        try:
            assert paused.wait(10)
            with pytest.raises(OSError, match="busy"):
                load(root)
            with pytest.raises(OSError, match="busy"):
                read_baseline(root)
            assert run(["check", str(root)]) == 3
            output = capsys.readouterr().err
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
    monkeypatch.delenv("OGY_V3_LOCK_HOME")
    root = tmp_path / "entries"
    paths = []
    for name in ("first", "second"):
        home = tmp_path / name
        home.mkdir(mode=0o700)
        monkeypatch.setattr(pwd, "getpwuid", lambda uid, home=home: SimpleNamespace(pw_dir=str(home)))
        monkeypatch.setenv("HOME", str(tmp_path / "ignored-home"))
        monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "ignored-runtime"))
        monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "ignored-cache"))
        monkeypatch.setenv("TMPDIR", str(tmp_path / "ignored-temporary"))
        path = lock_path(root)
        assert path.parent == home / ".cache" / "ogy" / "v3-locks"
        with storage_lock.acquire(root, "independent user"):
            assert path.parent.stat().st_mode & 0o777 == 0o700
        paths.append(path)
    assert paths[0] != paths[1]


def test_symlink_parent_spelling_reads_the_base_it_locks_during_publication(tmp_path, monkeypatch):
    """ogy-qalc: a symlink followed by .. cannot recover another base's active undo."""
    project, other = tmp_path / "project", tmp_path / "other"
    (other / "subdir").mkdir(parents=True)
    project.mkdir()
    (project / "link").symlink_to(other / "subdir", target_is_directory=True)
    actual, lexical = other / "entries", project / "entries"
    spelling = project / "link" / ".." / "entries"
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


def test_registration_does_not_exclude_unrelated_marked_bases(tmp_path, monkeypatch):
    """ogy-5188b: established bases retain concurrency and same-base busy results."""
    root, other = tmp_path / "one" / "entries", tmp_path / "two" / "entries"
    assert save_batch(other, read_baseline(other, bootstrap=True), creates()).can_save
    baseline = read_baseline(other)
    original = storage_lock.ProcessLock.acquire_exclusive

    def acquire(path, **kwargs):
        if path.name == "registration.lock" and kwargs.get("label") == "ogy v3 put":
            pytest.fail("an established unrelated base must run while registration is held")
        return original(path, **kwargs)

    monkeypatch.setattr(storage_lock.ProcessLock, "acquire_exclusive", acquire)
    with storage_lock.acquire(root, "first save"):
        assert save_batch(other, baseline, edit(baseline.snapshot, 417)).can_save
        with pytest.raises(storage_lock.BusyError, match="busy"):
            load(root, bootstrap=True)
    assert load(other).entries["parameter/duration"].value("value") == 417


def test_registration_rechecks_boundary_and_releases_locks_on_refusal(tmp_path, monkeypatch):
    """ogy-5188b: a registration between discovery and acquisition cannot leave a stale scope."""
    root = tmp_path / "project" / "entries"
    nested = root / "parameter/entries"
    original = storage_lock.ProcessLock.acquire_exclusive
    inserted = False

    def acquire(path, **kwargs):
        nonlocal inserted
        if path.name == "registration.lock" and not inserted:
            inserted = True
            nested.mkdir(parents=True)
        return original(path, **kwargs)

    monkeypatch.setattr(storage_lock.ProcessLock, "acquire_exclusive", acquire)
    with pytest.raises(ValueError, match="nested base"), storage_lock.acquire(root, "stale boundary"):
        pass
    with storage_lock.acquire(tmp_path / "other" / "entries", "released registration"):
        assert inserted and not storage_lock.base_path(root).exists()


@pytest.mark.parametrize("metadata", [None, "unrelated", "same"])
def test_unrelated_or_unrecorded_registration_queues_without_false_busy(tmp_path, monkeypatch, metadata):
    """ogy-5188b: registration queues without trusting an informational holder record."""
    root = tmp_path / "facts/entries"
    # Establish the protected metadata directory before taking the primitive directly.
    with storage_lock.acquire(root, "setup"):
        pass
    registration = lock_path(root).with_name("registration.lock")
    waiting = Event()
    scope = root if metadata == "same" else tmp_path / "other"
    holder = hold_registration(registration, meta={} if metadata is None else {"scope": str(scope)})
    observe_registration(monkeypatch, waiting)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(storage_lock.acquire, root, "queued first save")
        pending.add_done_callback(lambda future: waiting.set())
        try:
            waiting.wait()
            assert not pending.done()
        finally:
            holder.release()
        with pending.result():
            pass


def test_registration_uses_the_physical_envelope_for_aliases(tmp_path, monkeypatch):
    """ogy-5188b: marker classification uses the physical identity, including an alias's layout."""
    actual, alias = tmp_path / "actual", tmp_path / "alias"
    assert save_batch(actual / "entries", read_baseline(actual / "entries", bootstrap=True), creates()).can_save
    alias.symlink_to(actual / "entries", target_is_directory=True)
    assert lock_path(alias) == lock_path(actual / "entries")
    original = storage_lock.ProcessLock.acquire_exclusive

    def acquire(path, **kwargs):
        if path.name == "registration.lock" and kwargs.get("label") == "aliased established base":
            pytest.fail("an alias of a marked base must retain its established layout")
        return original(path, **kwargs)

    monkeypatch.setattr(storage_lock.ProcessLock, "acquire_exclusive", acquire)
    with storage_lock.acquire(tmp_path / "unmarked", "first save"), storage_lock.acquire(alias, "aliased established base"):
        pass


def observe_registration(monkeypatch, waiting):
    """Observe a blocked acquisition at the primitive's handshake, without polling or timeouts."""
    original = storage_lock.ProcessLock.acquire_exclusive

    def acquire(path, **kwargs):
        if path.name == "registration.lock":
            kwargs["on_wait"] = lambda state: waiting.set()
        return original(path, **kwargs)

    monkeypatch.setattr(storage_lock.ProcessLock, "acquire_exclusive", acquire)


def test_marked_interrupted_first_save_takes_registration_before_recovery(tmp_path, monkeypatch):
    """ogy-5188b: retained undo can remove a published marker, so it still reserves registration."""
    root = tmp_path / "facts/entries"
    with storage_lock.acquire(root, "setup"):
        pass
    root.mkdir(parents=True)
    marker = storage_lock.base_path(root)
    any_yaml.replace(marker, {"format": "ogy-v3", "constitution": "area/constitution"})
    journal = publication_recovery.journal_path(root)
    publication_recovery.retain_undo(
        root,
        publication_recovery.UndoRecord(
            {marker: publication_recovery.UndoImage(None, publication.digest_bytes(marker.read_bytes(), length=64))},
            set(),
            set(),
            {},
            set(),
        ),
    )
    held = hold_registration(lock_path(root).with_name("registration.lock"))
    waiting = Event()
    observe_registration(monkeypatch, waiting)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(load, root)
        pending.add_done_callback(lambda future: waiting.set())
        try:
            waiting.wait()
            assert not pending.done()
            assert marker.exists() and journal.exists()
        finally:
            held.release()
        assert not pending.result().errors
    assert not marker.exists() and not journal.exists()


def held_reader(root, connection):
    with storage_lock.reading(root):
        connection.send("reading")
        assert connection.poll(20)
        connection.recv()


def old_writer(path, connection):
    """The pre-shared-read protocol takes only the original base lock."""
    try:
        with storage_lock.ProcessLock.acquire_exclusive(path, create_parent=False):
            connection.send("writing")
            assert connection.poll(20)
            connection.recv()
    except storage_lock.LockHeldError:
        connection.send("busy")


@pytest.mark.parametrize("reader_first", [False, True])
def test_old_protocol_writer_and_shared_reader_exclude_each_other(tmp_path, *, reader_first):
    """ogy-bcmm7: the kernel enforces exclusion across writer versions."""
    root = tmp_path / "facts/entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    context = get_context("spawn")
    parent, child = context.Pipe()
    process = context.Process(target=old_writer, args=(lock_path(root), child))
    try:
        with ExitStack() as readers:
            if reader_first:
                readers.enter_context(storage_lock.reading(root))
            process.start()
            child.close()
            assert receive(parent) == ("busy" if reader_first else "writing")
            if not reader_first:
                with pytest.raises(storage_lock.BusyError, match="base busy"), storage_lock.reading(root):
                    pytest.fail("reader entered during old writer")
                parent.send("release")
            process.join(20)
            assert process.exitcode == 0
        with storage_lock.acquire(root, "after child"):
            pass
    finally:
        if process.is_alive():
            process.kill()
        process.join(20)
        parent.close()
        child.close()


@pytest.mark.parametrize("killed", [False, True])
def test_shared_readers_overlap_and_release_on_process_exit(tmp_path, *, killed):
    """ogy-lha9: independent readers overlap; writer exclusion ends even on SIGKILL."""
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    context = get_context("spawn")
    parent, child = context.Pipe()
    process = context.Process(target=held_reader, args=(root, child))
    try:
        process.start()
        child.close()
        assert receive(parent) == "reading"
        with storage_lock.reading(root):
            assert process.is_alive()
            with pytest.raises(storage_lock.BusyError), storage_lock.acquire(root, "writer"):
                pytest.fail("writer entered during reads")
        if killed:
            process.kill()
        else:
            parent.send("continue")
        process.join(20)
        assert not process.is_alive()
        with storage_lock.acquire(root, "after reader exit"):
            pass
    finally:
        if process.is_alive():
            process.kill()
        process.join(20)
        parent.close()
        child.close()


def test_many_nested_readers_and_unwind_errors(tmp_path):
    """ogy-bcmm7: shared reads have no slot cap; failed reads leak no locks."""
    root, other = tmp_path / "entries", tmp_path / "other" / "entries"
    for base in (root, other):
        assert save_batch(base, read_baseline(base, bootstrap=True), creates()).can_save
    with ExitStack() as readers:
        for _ in range(65):
            readers.enter_context(storage_lock.reading(root))
        with pytest.raises(storage_lock.BusyError), storage_lock.acquire(root, "nested writer"):
            pytest.fail("writer entered during same-process reads")
        with storage_lock.reading(other):
            pass
    with pytest.raises(ValueError, match="read failed"), storage_lock.reading(root):
        message = "read failed"
        raise ValueError(message)
    with storage_lock.acquire(root, "writer"):
        with pytest.raises(storage_lock.BusyError), storage_lock.acquire(root, "nested writer"):
            pass
        with pytest.raises(storage_lock.BusyError, match="base busy: another reader or writer holds"), storage_lock.reading(root):
            pass


@pytest.mark.parametrize("state", ["unmarked", "undo", "established"])
def test_readers_preserve_registration_and_recovery_exclusion(tmp_path, monkeypatch, state):
    """ogy-lha9: potentially mutating reads retain writer and registration ownership."""
    root = tmp_path / "facts/entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    if state == "unmarked":
        storage_lock.base_path(root).unlink()
    if state == "undo":
        lock_path(root).with_suffix(".undo").write_text("{}")
    waiting = Event()
    observe_registration(monkeypatch, waiting)
    with ExitStack() as reads, ThreadPoolExecutor(max_workers=1) as pool:
        reads.enter_context(storage_lock.reading(root))
        if state != "established":
            with pytest.raises(storage_lock.BusyError), storage_lock.reading(root):
                pass
        else:
            with storage_lock.reading(root):
                pass
        pending = pool.submit(storage_lock.acquire, tmp_path / "registration", "registration")
        pending.add_done_callback(lambda future: waiting.set())
        try:
            assert waiting.wait(20)
            if state == "established":
                with pending.result(timeout=20):
                    pass
            else:
                assert not pending.done()
        finally:
            reads.close()
            with pending.result(timeout=20):
                pass
    lock_path(root).with_suffix(".undo").unlink(missing_ok=True)


@pytest.mark.parametrize("command", ["check", "show"])
def test_cli_reads_overlap_and_put_remains_busy(tmp_path, monkeypatch, capsys, command):
    """ogy-lha9: both CLI reads enter the loader while the first still holds its lock."""
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    batch = tmp_path / "batch.yml"
    any_yaml.replace(batch, creates())
    paused, resume = Event(), Event()
    original = snapshot.load_locked

    def loading(*args, **kwargs):
        if not paused.is_set():
            paused.set()
            assert resume.wait(20)
        return original(*args, **kwargs)

    monkeypatch.setattr(snapshot, "load_locked", loading)
    arguments = [command, *(["parameter/duration"] if command == "show" else []), str(root)]
    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(run, arguments)
        try:
            assert paused.wait(20)
            assert run(arguments) == 0
            assert not first.done()
            capsys.readouterr()
            assert run(["put", str(root), "--file", str(batch)]) == 3
            assert f"base busy: another reader or writer holds {lock_path(root)}; retry after it finishes" in capsys.readouterr().err
        finally:
            resume.set()
        assert first.result(timeout=20) == 0
