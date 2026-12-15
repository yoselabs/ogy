"""Private lock namespaces isolate sessions without changing base identity."""

import os
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import get_context
from pathlib import Path
from threading import Event
from types import SimpleNamespace

import any_yaml
import pytest
from tests import conftest
from tests.test_v3_writer import creates

from ogy.v3 import storage_lock
from ogy.v3.cli import run
from ogy.v3.storage import read_baseline
from ogy.v3.storage_lock import acquire, lock_path
from ogy.v3.writer import save_batch


def isolated_home(tmp_path, monkeypatch):
    folder = tmp_path / "locks"
    folder.mkdir(mode=0o700)
    monkeypatch.setenv("OGY_V3_LOCK_HOME", str(folder))
    return folder


def aged(path):
    path.touch()
    os.utime(path, (1, 1))


@pytest.mark.parametrize("suffix", [".lock", "registration.lock"])
def test_prune_only_removes_old_unheld_metadata(tmp_path, monkeypatch, suffix):
    """ogy-jaewa: held base and registration survive; undo is never metadata."""
    folder = isolated_home(tmp_path, monkeypatch)
    held = folder / (suffix if suffix == "registration.lock" else "a" * 64 + suffix)
    old, fresh, undo = folder / ("b" * 64 + ".lock"), folder / ("c" * 64 + ".lock"), folder / ("b" * 64 + ".undo")
    aged(old)
    fresh.touch()
    aged(undo)
    with storage_lock.verified_lock(held, "held"):
        os.utime(held, (1, 1))
        observed = storage_lock.prune(dry_run=True)
        assert observed.eligible == 1 and observed.busy == 1 and observed.fresh == 1
        assert observed.removed == 0 and old.exists()
        result = storage_lock.prune()
        assert result.removed == 1 and result.busy == 1 and result.fresh == 1
        assert held.exists() and fresh.exists() and undo.exists() and not old.exists()
        with pytest.raises(storage_lock.LockHeldError):
            storage_lock.verified_lock(held, "still excluded")
    assert storage_lock.prune(min_age_seconds=0).removed == 2
    assert undo.exists()


def opening_contender(path, connection, shared):
    """Pause after open, before the dependency flocks, without touching its private API."""
    original = os.open
    paused = False

    def opening(candidate, flags, *args, **kwargs):
        nonlocal paused
        fd = original(candidate, flags, *args, **kwargs)
        if Path(candidate) == path and not paused:
            paused = True
            connection.send("opened")
            assert connection.poll(20)
            connection.recv()
        return fd

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(os, "open", opening)
        try:
            with storage_lock.flock_lock(path) if shared else storage_lock.verified_lock(path, "contender"):
                connection.send("held")
                assert connection.poll(20)
                connection.recv()
        except storage_lock.LockHeldError:
            connection.send("busy")
    connection.close()


@pytest.mark.parametrize("replacement", [False, True])
@pytest.mark.parametrize("shared", [False, True])
def test_open_before_prune_cannot_admit_an_orphaned_holder(tmp_path, monkeypatch, *, replacement, shared):
    """ogy-jaewa: a pre-opened inode must retry at the path after prune unlinks it."""
    folder = isolated_home(tmp_path, monkeypatch)
    path = folder / ("a" * 64 + ".lock")
    aged(path)
    context = get_context("spawn")
    parent, child = context.Pipe()
    process = context.Process(target=opening_contender, args=(path, child, shared))
    try:
        process.start()
        child.close()
        assert parent.poll(20) and parent.recv() == "opened"
        assert storage_lock.prune().removed == 1
        assert not path.exists()
        if replacement:
            with storage_lock.verified_lock(path, "new inode holder"):
                parent.send("continue")
                assert parent.poll(20) and parent.recv() == "busy"
        else:
            parent.send("continue")
            assert parent.poll(20) and parent.recv() == "held"
            assert path.exists()
            with pytest.raises(storage_lock.LockHeldError):
                storage_lock.verified_lock(path, "excluded")
            parent.send("release")
        process.join(20)
        assert process.exitcode == 0
    finally:
        if process.is_alive():
            process.kill()
        process.join(20)
        parent.close()
        child.close()


def test_identity_retry_is_bounded_and_releases_every_handle(tmp_path, monkeypatch):
    folder = isolated_home(tmp_path, monkeypatch)
    path = folder / ("a" * 64 + ".lock")
    monkeypatch.setattr(storage_lock, "holder", lambda path: None)
    with pytest.raises(storage_lock.BusyError, match="identity"):
        storage_lock.verified_lock(path, "disappearing")
    with storage_lock.ProcessLock.acquire_exclusive(path):
        pass


@pytest.mark.parametrize("failure", ["missing", "replaced", "inspection", "body", "flock"])
def test_shared_identity_and_error_paths_close_noninheritable_descriptors(tmp_path, monkeypatch, failure):
    """ogy-bcmm7: every unsuccessful shared acquisition and read closes its fd."""
    folder = isolated_home(tmp_path, monkeypatch)
    path = folder / ("a" * 64 + ".lock")
    original_open, original_inspect = os.open, storage_lock.inspect_path
    descriptors = []

    def opening(*args, **kwargs):
        fd = original_open(*args, **kwargs)
        assert not os.get_inheritable(fd)
        descriptors.append(fd)
        return fd

    def inspecting(candidate, **kwargs):
        if failure == "inspection":
            message = "inspection failed"
            raise ValueError(message)
        if failure == "missing":
            return None
        if failure == "replaced":
            current = original_inspect(candidate)
            assert current is not None
            return SimpleNamespace(st_dev=current.st_dev + 1, st_ino=current.st_ino)
        return original_inspect(candidate, **kwargs)

    def failed_flock(*args):
        message = "flock failed"
        raise OSError(message)

    monkeypatch.setattr(os, "open", opening)
    monkeypatch.setattr(storage_lock, "inspect_path", inspecting)
    if failure == "flock":
        monkeypatch.setattr(storage_lock.fcntl, "flock", failed_flock)
    expected = storage_lock.BusyError if failure in {"missing", "replaced"} else (OSError if failure == "flock" else ValueError)
    with pytest.raises(expected), storage_lock.flock_lock(path):
        message = "read failed"
        raise ValueError(message)
    assert len(descriptors) == (storage_lock.IDENTITY_ATTEMPTS if failure in {"missing", "replaced"} else 1)
    for fd in descriptors:
        with pytest.raises(OSError):
            os.fstat(fd)


@pytest.mark.parametrize("stale", [False, True])
def test_shared_holders_preserve_record_and_prune_refuses(tmp_path, monkeypatch, *, stale):
    """ogy-bcmm7: empty or old records are informational; flock alone excludes writers."""
    folder = isolated_home(tmp_path, monkeypatch)
    path = folder / ("a" * 64 + ".lock")
    if stale:
        with storage_lock.verified_lock(path, "old holder"):
            pass
    else:
        path.touch(mode=0o600)
    before = path.read_bytes()
    os.utime(path, (1, 1))
    with storage_lock.flock_lock(path):
        assert path.read_bytes() == before
        with pytest.raises(storage_lock.LockHeldError) as error:
            storage_lock.verified_lock(path, "refused writer")
        assert error.value.pid == (os.getpid() if stale else None)
        assert storage_lock.prune(dry_run=True).busy == 1
        assert storage_lock.prune().busy == 1
        assert path.read_bytes() == before
    with storage_lock.verified_lock(path, "released reader"):
        pass


def test_undo_discovered_after_shared_acquisition_keeps_exclusive_registration(tmp_path, monkeypatch):
    """ogy-bcmm7: a dead writer's newly discovered undo requires exclusive recovery."""
    folder = isolated_home(tmp_path, monkeypatch)
    root = tmp_path / "facts"
    root.mkdir()
    any_yaml.replace(root / "base.yml", {"format": "ogy-v3"})
    path = lock_path(root)
    original = storage_lock.registration_needed
    calls = 0

    def checking(base, candidate):
        nonlocal calls
        calls += 1
        if calls == 2:
            path.with_suffix(".undo").write_text("{}")
        return original(base, candidate)

    monkeypatch.setattr(storage_lock, "registration_needed", checking)
    with storage_lock.reading(root):
        with pytest.raises(storage_lock.LockHeldError):
            storage_lock.ProcessLock.acquire_exclusive(folder / "registration.lock")
        with pytest.raises(storage_lock.BusyError), storage_lock.reading(root):
            pytest.fail("recovery admitted a second reader")
    with storage_lock.acquire(root, "released recovery"):
        pass


def test_prune_rechecks_identity_before_unlink(tmp_path, monkeypatch):
    folder = isolated_home(tmp_path, monkeypatch)
    path = folder / ("a" * 64 + ".lock")
    aged(path)
    entered, resume = Event(), Event()
    original = storage_lock.flock_lock

    def acquiring(candidate, *args, **kwargs):
        if candidate == path:
            entered.set()
            assert resume.wait(20)
        return original(candidate, *args, **kwargs)

    monkeypatch.setattr(storage_lock, "flock_lock", acquiring)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(storage_lock.prune)
        try:
            assert entered.wait(20)
            path.unlink()
            with storage_lock.verified_lock(path, "concurrent holder"):
                resume.set()
                assert pending.result(timeout=20).busy == 1
                assert path.exists()
        finally:
            resume.set()


@pytest.mark.parametrize("dry_run", [False, True])
def test_prune_skips_a_replaced_candidate_even_when_unheld(tmp_path, monkeypatch, *, dry_run):
    """ogy-bcmm7: both modes compare acquisition with the original age sample."""
    folder = isolated_home(tmp_path, monkeypatch)
    path = folder / ("a" * 64 + ".lock")
    aged(path)
    original = storage_lock.os.open
    replaced = False
    retained = path.open("rb")
    replacement = b"replacement holder"

    def acquiring(candidate, *args, **kwargs):
        nonlocal replaced
        if Path(candidate) == path and not replaced:
            replaced = True
            candidate.unlink()
            candidate.write_bytes(replacement)
            os.utime(candidate, ns=(1, 1))
        return original(candidate, *args, **kwargs)

    monkeypatch.setattr(storage_lock.os, "open", acquiring)
    with retained:
        result = storage_lock.prune(dry_run=dry_run)
    assert result.changed == 1 and result.eligible == 0 and result.removed == 0
    assert path.exists()
    if dry_run:
        assert path.read_bytes() == replacement and path.stat().st_mtime_ns == 1


@pytest.mark.parametrize("stale", [False, True])
@pytest.mark.parametrize("command", ["answer", "put"])
def test_cli_writes_report_busy_for_shared_holders(tmp_path, monkeypatch, capsys, command, *, stale):
    """ogy-bcmm7: shared-reader contention never attributes ownership to stale records."""
    isolated_home(tmp_path, monkeypatch)
    root = tmp_path / "base"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    path = lock_path(root)
    path.write_text('{"pid": 2147483647, "label": "dead writer"}' if stale else "")
    batch = tmp_path / "batch.yml"
    any_yaml.replace(batch, creates())
    arguments = (
        ["put", str(root), "--file", str(batch)]
        if command == "put"
        else ["answer", str(root), "decision/missing", "yes", "--seen", "unused", "--said", "Agreed"]
    )
    before = path.read_bytes(), path.stat().st_mtime_ns
    with storage_lock.reading(root):
        assert run(arguments) == 3
    output = capsys.readouterr().out
    assert f"base busy: another reader or writer holds {path}; retry after it finishes" in output
    assert not any(word in output for word in ("pid", "inherited", "unknown process"))
    assert (path.read_bytes(), path.stat().st_mtime_ns) == before


def test_every_protocol_lock_checks_a_fresh_nonce(tmp_path, monkeypatch):
    """ogy-jaewa: exclusive base and registration use the verified nonce handshake."""
    folder = isolated_home(tmp_path, monkeypatch)
    root = tmp_path / "facts"
    path = lock_path(root)
    original = storage_lock.ProcessLock.acquire_exclusive
    observed, nonces = set(), set()

    def acquiring(candidate, **kwargs):
        nonce = kwargs["meta"]["nonce"]
        assert nonce not in nonces
        nonces.add(nonce)
        observed.add(candidate)
        return original(candidate, **kwargs)

    monkeypatch.setattr(storage_lock.ProcessLock, "acquire_exclusive", acquiring)
    with acquire(root, "first save"):
        pass
    root.mkdir()
    any_yaml.replace(root / "base.yml", {"format": "ogy-v3"})
    with storage_lock.reading(root):
        pass
    assert observed == {
        path,
        folder / "registration.lock",
    }


@pytest.mark.parametrize("age", [-1, float("nan"), float("inf")])
def test_prune_bad_age_does_not_access_metadata(monkeypatch, age):
    def unexpected():
        pytest.fail("bad age accessed the filesystem")

    monkeypatch.setattr(storage_lock, "lock_home", unexpected)
    with pytest.raises(ValueError, match="age"):
        storage_lock.prune(min_age_seconds=age)


def holding_metadata(path, connection):
    with storage_lock.verified_lock(path, "killable holder"):
        connection.send("held")
        assert connection.poll(20)
        connection.recv()


def test_killed_holder_can_be_pruned(tmp_path, monkeypatch):
    """ogy-jaewa: SIGKILL releases the kernel lock without requiring stale-holder breaking."""
    folder = isolated_home(tmp_path, monkeypatch)
    path = folder / "registration.lock"
    context = get_context("spawn")
    parent, child = context.Pipe()
    process = context.Process(target=holding_metadata, args=(path, child))
    try:
        process.start()
        child.close()
        assert parent.poll(20) and parent.recv() == "held"
        os.utime(path, (1, 1))
        assert storage_lock.prune().busy == 1
        assert path.exists()
        process.kill()
        process.join(20)
        assert process.exitcode == -9
        assert storage_lock.prune().removed == 1
        assert not path.exists()
    finally:
        if process.is_alive():
            process.kill()
        process.join(20)
        parent.close()
        child.close()


@pytest.mark.parametrize(
    "arguments",
    [
        ["--help"],
        ["prune", "--help"],
        ["prune", "--unknown"],
        ["prune", "--older-than", "nan"],
        ["prune", "--older-than", "-1"],
        ["prune", "--rev", "."],
        ["prune", "--repo", "."],
    ],
)
def test_lock_command_help_and_usage_do_not_access_metadata(monkeypatch, capsys, arguments):
    def unexpected():
        pytest.fail("help or bad usage accessed metadata")

    monkeypatch.setattr(storage_lock, "lock_home", unexpected)
    with pytest.raises(SystemExit) as error:
        run(["locks", *arguments])
    assert error.value.code == (0 if "--help" in arguments else 2)
    if "--help" in arguments:
        assert "--older-than" in capsys.readouterr().out


def test_lock_command_dry_run_then_prune_reports_counts(tmp_path, monkeypatch, capsys):
    """ogy-jaewa: maintenance needs no base and leaves undo and unknown files untouched."""
    folder = isolated_home(tmp_path, monkeypatch)
    path = folder / ("a" * 64 + ".lock")
    undo = folder / ("a" * 64 + ".undo")
    unknown = folder / "unknown.lock"
    for candidate in (path, undo, unknown):
        aged(candidate)
    with storage_lock.verified_lock(path, "released holder"):
        pass
    os.utime(path, (1, 1))
    before, record = path.stat(), path.read_bytes()
    assert run(["locks", "prune", "--dry-run"]) == 0
    assert capsys.readouterr().out == "locks dry run: scanned 1, eligible 1, removed 0, busy 0, fresh 0, changed 0\n"
    assert path.exists() and undo.exists() and unknown.exists()
    after = path.stat()
    assert (after.st_mtime_ns, after.st_ctime_ns, after.st_ino, after.st_size) == (
        before.st_mtime_ns,
        before.st_ctime_ns,
        before.st_ino,
        before.st_size,
    )
    assert path.read_bytes() == record
    assert run(["locks", "prune"]) == 0
    golden = Path(__file__).parent / "golden" / "v3" / "locks-prune.txt"
    assert capsys.readouterr().out == golden.read_text()
    assert not path.exists() and undo.exists() and unknown.exists()


def test_dry_run_does_not_create_a_missing_namespace(tmp_path, monkeypatch):
    folder = tmp_path / "absent"
    monkeypatch.setenv("OGY_V3_LOCK_HOME", str(folder))
    assert storage_lock.prune(dry_run=True).scanned == 0
    assert not folder.exists()


def test_session_lock_path_stays_in_private_folder(tmp_path, private_lock_folder):
    assert lock_path(tmp_path / "entries").parent == private_lock_folder


@pytest.mark.parametrize(
    "value", ["", "locks", "./locks", "../locks", "/metadata/../locks", "/metadata/./locks", "/metadata//locks", "/metadata/locks/"]
)
def test_override_refuses_unstable_identity_before_file_access(tmp_path, monkeypatch, value):
    """ogy-oarel: invalid identities fail before inspecting the base or metadata."""
    monkeypatch.setenv("OGY_V3_LOCK_HOME", value)
    with pytest.raises(ValueError, match="OGY_V3_LOCK_HOME"):
        storage_lock.lock_home()

    def unexpected_access(*args, **kwargs):
        pytest.fail("invalid lock identity reached filesystem inspection")

    monkeypatch.setattr(storage_lock, "working_root", unexpected_access)
    with pytest.raises(ValueError, match="OGY_V3_LOCK_HOME"):
        acquire(tmp_path / "entries", "invalid identity")


def report_relative_lock_home(cwd, connection):
    os.chdir(cwd)
    try:
        result = str(storage_lock.lock_home())
    except ValueError as error:
        result = str(error)
    connection.send(result)
    connection.close()


def test_spawned_session_refuses_relative_identity_from_different_cwd(tmp_path, monkeypatch):
    """ogy-oarel: inheriting a relative namespace cannot split exclusion by cwd."""
    monkeypatch.setenv("OGY_V3_LOCK_HOME", "locks")
    context = get_context("spawn")
    parent, child = context.Pipe()
    process = context.Process(target=report_relative_lock_home, args=(tmp_path, child))
    try:
        process.start()
        child.close()
        with pytest.raises(ValueError, match="OGY_V3_LOCK_HOME") as error:
            storage_lock.lock_home()
        assert parent.poll(20)
        assert parent.recv() == str(error.value)
        process.join(20)
        assert process.exitcode == 0
    finally:
        if process.is_alive():
            process.kill()
        process.join(20)
        parent.close()
        child.close()


@pytest.mark.parametrize("fault", ["owner", "symlink", "readable", "writable"])
def test_override_refuses_unprotected_metadata_directory(tmp_path, monkeypatch, fault):
    folder = tmp_path / "locks"
    if fault == "symlink":
        actual = tmp_path / "actual"
        actual.mkdir(mode=0o700)
        folder.symlink_to(actual, target_is_directory=True)
    else:
        folder.mkdir(mode=0o700)
        folder.chmod({"readable": 0o755, "writable": 0o777}.get(fault, 0o700))
    monkeypatch.setenv("OGY_V3_LOCK_HOME", str(folder))
    inspect = storage_lock.inspect_path

    def inspecting(path, **kwargs):
        metadata = inspect(path, **kwargs)
        if path == folder and fault == "owner":
            assert metadata is not None
            return SimpleNamespace(st_mode=metadata.st_mode, st_uid=os.getuid() + 1)
        return metadata

    monkeypatch.setattr(storage_lock, "inspect_path", inspecting)
    with pytest.raises(OSError, match="owned and protected"):
        acquire(tmp_path / "entries", "wrong owner")
    assert not list(folder.iterdir())


def report_lock_home(root, connection):
    connection.send((os.environ["OGY_V3_LOCK_HOME"], str(lock_path(root).parent)))
    connection.close()


def test_spawned_session_inherits_private_lock_folder(tmp_path, private_lock_folder):
    context = get_context("spawn")
    parent, child = context.Pipe()
    process = context.Process(target=report_lock_home, args=(tmp_path / "entries", child))
    try:
        process.start()
        child.close()
        assert parent.poll(20)
        assert parent.recv() == (str(private_lock_folder), str(private_lock_folder))
        process.join(20)
        assert process.exitcode == 0
    finally:
        if process.is_alive():
            process.kill()
        process.join(20)
        parent.close()
        child.close()


@pytest.mark.parametrize("leftover", [False, True])
def test_session_cleanup_removes_retained_inodes_and_checks_leftovers(tmp_path, tmp_path_factory, *, leftover):
    session = conftest.private_lock_folder._get_wrapped_function()(tmp_path_factory)
    folder = next(session)
    with acquire(tmp_path / "entries", "cleanup scenario"):
        pass
    assert list(folder.iterdir())  # Release retains inodes until every contender has exited.
    extra = folder.parent / "unexpected"
    if leftover:
        extra.touch()
        with pytest.raises(AssertionError, match="tests left 1 entries beside the lock folder"):
            session.close()
        extra.unlink()
    else:
        session.close()
    assert not folder.exists()
    assert not list(folder.parent.iterdir())
