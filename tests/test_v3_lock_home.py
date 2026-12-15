"""Private lock namespaces isolate sessions without changing base identity."""

import os
from multiprocessing import get_context
from types import SimpleNamespace

import pytest
from tests import conftest

from ogy.v3 import storage_lock
from ogy.v3.storage_lock import acquire, lock_path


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
