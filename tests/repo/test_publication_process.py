"""Lifecycle failures of the publication interruption helper."""

from __future__ import annotations

import os
import signal
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from functools import partial
from multiprocessing import get_context
lazy from collections.abc import Generator
lazy from multiprocessing.connection import Connection
lazy from pathlib import Path
lazy from typing import Never

import pytest
from tests import publication_process as process_module
from tests.write.test_v3_publication import publication_fixture

lazy from ogy.entries.model import Value


def hung_publication(ready: Connection) -> Never:
    ready.send(os.getpid())
    while True:
        signal.pause()


def controlled_deadline(control: Connection) -> float:
    assert control.poll(30), "test did not release the publication deadline"
    seconds = control.recv()
    assert isinstance(seconds, float)
    return time.monotonic() + seconds


def failed_diagnostic(*args: object, **kwargs: object) -> Never:
    message = "stderr failed"
    raise OSError(message)


def alarm_publication(*args: object, **kwargs: object) -> Never:
    assert all(signal.getsignal(signum) == signal.SIG_DFL for signum in (signal.SIGTERM, signal.SIGINT, signal.SIGALRM))
    assert 0 < signal.getitimer(signal.ITIMER_REAL)[0] <= 60
    os.kill(os.getpid(), signal.SIGALRM)
    os._exit(2)


def configured_zygote(connection: Connection, ready: Connection, control: Connection, mode: str) -> None:
    if mode == "hang":
        original = process_module.interrupted_publication

        def work(
            root: Path,
            events: dict[str, Value],
            content: dict[str, Value],
            stop: int,
            connection: Connection,
            *,
            recovering: bool = False,
        ) -> Never:
            if root.name == "hang":
                hung_publication(ready)
            else:
                original(root, events, content, stop, connection, recovering=recovering)

        process_module.interrupted_publication = work
        process_module.publication_deadline = partial(controlled_deadline, control=control)
    elif mode == "diagnostic":
        process_module.traceback.print_exception = failed_diagnostic
    elif mode == "alarm":
        process_module.interrupted_publication = alarm_publication
    process_module.zygote(connection)


@contextmanager
def configured_helper(mode: str = "normal") -> Generator[tuple[process_module.PublicationZygote, Connection, Connection]]:
    context = get_context("spawn")
    receive, ready = context.Pipe(duplex=False)
    control, release = context.Pipe(duplex=False)
    helper = process_module.PublicationZygote()
    helper.process.close()
    helper.process = context.Process(target=configured_zygote, args=(helper.child, ready, control, mode))
    try:
        with helper.running():
            ready.close()
            control.close()
            yield helper, receive, release
    finally:
        receive.close()
        ready.close()
        control.close()
        release.close()


def start_hang(helper: process_module.PublicationZygote, receive: Connection, root: Path) -> int:
    helper.connection.send((root / "hang", {}, {}, 0, False))
    assert receive.poll(30), "grandchild did not publish its PID"
    pid = receive.recv()
    assert isinstance(pid, int) and pid > 0
    return pid


def assert_gone(pid: int) -> None:
    deadline = time.monotonic() + 65
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        time.sleep(0.01)
    pytest.fail(f"publication process {pid} survived cleanup")


def test_helper_crash(tmp_path: Path) -> None:
    with configured_helper() as (helper, _receive, _release):
        helper.process.kill()
        helper.process.join(30)
        with pytest.raises(AssertionError, match="helper crashed"):
            helper.run_interruption(tmp_path / "missing", {}, {})


def test_hung_grandchild_is_killed_and_reaped(tmp_path: Path) -> None:
    root = tmp_path / "entries"
    _baseline, events, content = publication_fixture(root)
    with configured_helper("hang") as (helper, receive, release):
        with ThreadPoolExecutor(max_workers=1) as executor:
            pending = executor.submit(helper.run_interruption, tmp_path / "hang", {}, {})
            assert receive.poll(30), "grandchild did not publish its PID"
            pid = receive.recv()
            release.send(0.05)
            with pytest.raises(AssertionError, match=r"grandchild failed \(exitcode 137\)"):
                pending.result(timeout=35)
        assert_gone(pid)
        release.send(30.0)
        assert helper.run_interruption(root, events, content)[0] == 0


@pytest.mark.parametrize("stale", [False, True])
def test_stale_root_reports_child_failure(tmp_path: Path, *, stale: bool) -> None:
    root = tmp_path / "stale"
    if stale:
        root.mkdir()
        root.rmdir()
    with configured_helper() as (helper, _receive, _release), pytest.raises(AssertionError, match=r"grandchild failed \(exitcode 1\)"):
        helper.run_interruption(root, {}, {})


def test_termination_reaps_active_grandchild(tmp_path: Path) -> None:
    with configured_helper("hang") as (helper, receive, release):
        pid = start_hang(helper, receive, tmp_path)
        release.send(0.05)
        helper.close()
        helper.close()
        assert_gone(pid)


def test_failed_diagnostic_still_exits_child(tmp_path: Path) -> None:
    with configured_helper("diagnostic") as (helper, _receive, _release):
        with pytest.raises(AssertionError, match=r"grandchild failed \(exitcode 1\)"):
            helper.run_interruption(tmp_path / "missing", {}, {})
        assert helper.process.is_alive()
        with pytest.raises(AssertionError, match=r"grandchild failed \(exitcode 1\)"):
            helper.run_interruption(tmp_path / "missing-again", {}, {})


def test_close_before_start_and_failed_start(monkeypatch: pytest.MonkeyPatch) -> None:
    helper = process_module.PublicationZygote()
    helper.close()
    helper.close()
    helper = process_module.PublicationZygote()

    def fail_start() -> Never:
        message = "start failed"
        raise RuntimeError(message)

    monkeypatch.setattr(helper, "start", fail_start)
    with pytest.raises(RuntimeError, match="start failed"), helper.running():
        pytest.fail("failed setup yielded")
    assert helper.closed and helper.connection.closed and helper.child.closed
    helper.close()


def test_child_owns_alarm_and_helper_ignores_interrupt(tmp_path: Path) -> None:
    with configured_helper("alarm") as (helper, _receive, _release):
        with pytest.raises(AssertionError, match=r"grandchild failed \(exitcode 142\)"):
            helper.run_interruption(tmp_path, {}, {})
        assert helper.process.pid is not None
        os.kill(helper.process.pid, signal.SIGINT)
        with pytest.raises(AssertionError, match=r"grandchild failed \(exitcode 142\)"):
            helper.run_interruption(tmp_path, {}, {})


def test_start_failure_after_launch_still_closes_helper(monkeypatch: pytest.MonkeyPatch) -> None:
    helper = process_module.PublicationZygote()
    start = helper.start

    def failed_start() -> Never:
        start()
        message = "failed after launch"
        raise RuntimeError(message)

    monkeypatch.setattr(helper, "start", failed_start)
    with pytest.raises(RuntimeError, match="failed after launch"), helper.running():
        pytest.fail("failed setup yielded")
    assert helper.closed and helper.connection.closed and helper.child.closed
    helper.close()


def test_helper_exits_on_eof() -> None:
    with process_module.PublicationZygote().running() as helper:
        helper.connection.close()
        helper.process.join(30)
        assert helper.process.exitcode == 0
