"""Lifecycle failures of the publication interruption helper."""

from __future__ import annotations

import os
import signal
from functools import partial
from multiprocessing import get_context
lazy from multiprocessing.connection import Connection
lazy from pathlib import Path
lazy from typing import Never

import pytest
from tests import publication_process as process_module

lazy from ogy.v3.model import Value


def hung_publication(
    root: Path,
    events: dict[str, Value],
    content: dict[str, Value],
    stop: int,
    connection: Connection,
    *,
    recovering: bool = False,
    ready: Connection,
) -> Never:
    ready.send(os.getpid())
    while True:
        signal.pause()


def hung_helper(connection: Connection, ready: Connection) -> None:
    process_module.interrupted_publication = partial(hung_publication, ready=ready)
    alarm = signal.alarm

    def short_deadline(seconds: int) -> int:
        return alarm(min(seconds, 1))

    signal.alarm = short_deadline
    process_module.zygote(connection)


def test_helper_crash(tmp_path: Path) -> None:
    helper = process_module.PublicationZygote()
    helper.start()
    try:
        helper.process.kill()
        helper.process.join(30)
        with pytest.raises(AssertionError, match="helper crashed"):
            helper.run_interruption(tmp_path / "missing", {}, {})
    finally:
        helper.close()


def test_hung_grandchild_is_killed_and_reaped(tmp_path: Path) -> None:
    helper = process_module.PublicationZygote()
    receive, ready = get_context("spawn").Pipe(duplex=False)
    helper.process = get_context("spawn").Process(target=hung_helper, args=(helper.child, ready))
    helper.start()
    ready.close()
    try:
        helper.connection.send((tmp_path / "missing", {}, {}, 0, False))
        assert receive.poll(30)
        pid = receive.recv()
        assert helper.connection.poll(30)
        status, boundaries, failure = helper.connection.recv()
        assert status is None and boundaries == []
        assert "did not finish within 30 seconds" in failure
        with pytest.raises(ProcessLookupError):
            os.kill(pid, 0)
    finally:
        receive.close()
        helper.close()


def test_stale_root_reports_child_failure(tmp_path: Path) -> None:
    helper = process_module.PublicationZygote()
    helper.start()
    root = tmp_path / "stale"
    root.mkdir()
    root.rmdir()
    try:
        with pytest.raises(AssertionError, match="grandchild failed"):
            helper.run_interruption(root, {}, {})
    finally:
        helper.close()


def test_termination_reaps_active_grandchild(tmp_path: Path) -> None:
    helper = process_module.PublicationZygote()
    receive, ready = get_context("spawn").Pipe(duplex=False)
    helper.process = get_context("spawn").Process(target=hung_helper, args=(helper.child, ready))
    helper.start()
    ready.close()
    try:
        helper.connection.send((tmp_path / "missing", {}, {}, 0, False))
        assert receive.poll(30)
        pid = receive.recv()
        helper.process.terminate()
        helper.process.join(30)
        assert not helper.process.is_alive()
        with pytest.raises(ProcessLookupError):
            os.kill(pid, 0)
    finally:
        receive.close()
        helper.close()
