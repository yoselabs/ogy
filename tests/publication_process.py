"""Hard-stop publication children forked by one single-threaded spawned helper per test."""

from __future__ import annotations

import os
import signal
import sys
import tempfile
import traceback
from multiprocessing import get_context
from pathlib import Path
lazy from multiprocessing.connection import Connection
lazy from types import FrameType

import pytest
from tests.v3_records import fixture_event

from ogy.v3 import mutations, publication_recovery
from ogy.v3.inspections import fingerprint
from ogy.v3.model import Value, record_data
from ogy.v3.snapshot import base_path, load
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch


class InterruptedStream:
    """Put a real partial write on disk before the uncatchable stop."""

    def __init__(self, stream, boundary):
        self.stream, self.boundary = stream, boundary

    def __enter__(self):
        self.stream.__enter__()
        return self

    def __exit__(self, *args):
        return self.stream.__exit__(*args)

    def __getattr__(self, name):
        return getattr(self.stream, name)

    def write(self, data):
        split = max(1, len(data) // 2)
        written = self.stream.write(data[:split])
        self.stream.flush()
        self.boundary("write", self.stream.fileno())
        return written + self.stream.write(data[split:])


def publication_boundaries(root, stop, connection):
    """Observe file creation, partial writes and every durable recovery operation."""
    journal = publication_recovery.journal_path(root)
    boundaries = []

    def boundary(kind, target, dir_fd=None):
        if isinstance(target, int):
            target = Path(f"/proc/self/fd/{target}").readlink()
        path = Path(target)
        if dir_fd is not None and not path.is_absolute():
            path = Path(f"/proc/self/fd/{dir_fd}").readlink() / path
        if not (
            path.is_relative_to(root)
            or path == base_path(root)
            or (path.parent == base_path(root).parent and path.name.startswith(f".{base_path(root).name}."))
            or path == journal
            or (path.parent == journal.parent and path.name.startswith(f".{journal.name}."))
        ):
            return
        boundaries.append((kind, str(path)))
        if len(boundaries) == stop:
            connection.send(boundaries)
            os._exit(73)

    def wrap(original, kind, target_index=0):
        def operation(*args, **kwargs):
            result = original(*args, **kwargs)
            boundary(kind, args[target_index], kwargs.get("dir_fd"))
            return result

        return operation

    mkstemp, fdopen = tempfile.mkstemp, os.fdopen

    def temporary(*args, **kwargs):
        descriptor, path = mkstemp(*args, **kwargs)
        boundary("temporary", path)
        return descriptor, path

    def opening(fd, *args, **kwargs):
        return InterruptedStream(fdopen(fd, *args, **kwargs), boundary)

    patch = pytest.MonkeyPatch()
    patch.setattr(tempfile, "mkstemp", temporary)
    patch.setattr(os, "fdopen", opening)
    for name in ("replace", "link", "unlink", "chmod", "fchmod", "fsync", "rmdir"):
        setattr(os, name, wrap(getattr(os, name), name, 1 if name in {"replace", "link"} else 0))
    return boundaries


def interrupted_publication(root, events, content, stop, connection, *, recovering=False):
    boundaries = publication_boundaries(root, stop, connection)
    if recovering:
        assert not load(root).errors
    else:
        baseline = read_baseline(root)
        batch: Value = {
            "members": [
                {"address": "actor/helper", "create": {"area": "work"}},
                {"address": "term/obsolete", "withdraw": {"reason": "Retire draft."}},
            ],
            "inspection": {
                "absent": ["actor/helper"],
                "targets": [{"address": "term/obsolete", "seen": fingerprint(record_data(baseline.snapshot.entries["term/obsolete"]))}],
            },
        }
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(mutations, "new_event", lambda data: ("withdrawal", fixture_event(data, "withdrawal")))
            result = save_batch(root, baseline, batch, events=events, content=content)
        assert result.can_save, [(f.check, f.text) for f in result.findings]
    connection.send(boundaries)
    os._exit(0)


class PublicationZygote:
    """Spawn once per test; fork hard-stopped publications only in that single-threaded helper."""

    def __init__(self) -> None:
        context = get_context("spawn")
        self.connection, self.child = context.Pipe()
        self.process = context.Process(target=zygote, args=(self.child,))

    def start(self) -> None:
        self.process.start()
        self.child.close()

    def close(self) -> None:
        try:
            if self.process.is_alive():
                self.connection.send(None)
            if self.process.pid is not None:
                self.process.join(30)
        except BrokenPipeError, EOFError, OSError:
            pass
        finally:
            if self.process.is_alive():
                self.process.terminate()
                self.process.join(30)
            if self.process.is_alive():
                self.process.kill()
                self.process.join(30)
            self.connection.close()
            self.child.close()
            self.process.close()

    def run_interruption(
        self, root: Path, events: dict[str, Value], content: dict[str, Value], stop: int = 0, *, recovering: bool = False
    ) -> tuple[int, list[tuple[str, str]]]:
        try:
            self.connection.send((root, events, content, stop, recovering))
            assert self.connection.poll(30), "publication helper did not report within 30 seconds"
            status, boundaries, failure = self.connection.recv()
        except (EOFError, OSError) as error:
            self.process.join(30)
            message = f"publication helper crashed (exitcode {self.process.exitcode})"
            raise AssertionError(message) from error
        assert failure is None, failure
        assert status in (0, 73), f"publication grandchild failed (exitcode {status})"
        return status, boundaries


def deadline(signum: int, frame: FrameType | None) -> None:
    message = "publication grandchild did not finish within 30 seconds"
    raise TimeoutError(message)


def terminate(signum: int, frame: FrameType | None) -> None:
    raise SystemExit


def fork_publication(
    request: tuple[Path, dict[str, Value], dict[str, Value], int, bool], connection: Connection
) -> tuple[int, list[tuple[str, str]]]:
    root, events, content, stop, recovering = request
    parent, child = get_context("spawn").Pipe(duplex=False)
    pid = None
    reaped = False
    # A stop between fork and recording its PID must still reap the grandchild.
    blocked = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM, signal.SIGALRM})
    try:
        pid = os.fork()
        if pid == 0:
            try:
                parent.close()
                connection.close()
                signal.signal(signal.SIGTERM, signal.SIG_DFL)
                signal.pthread_sigmask(signal.SIG_SETMASK, blocked)
                interrupted_publication(root, events, content, stop, child, recovering=recovering)
            finally:
                if error := sys.exception():
                    traceback.print_exception(error)
                os._exit(1)
        child.close()
        signal.alarm(30)
        signal.pthread_sigmask(signal.SIG_SETMASK, blocked)
        assert parent.poll(30), "publication grandchild did not report its boundaries"
        boundaries = parent.recv()
        _, status = os.waitpid(pid, 0)
        reaped = True
        return os.waitstatus_to_exitcode(status), boundaries
    finally:
        signal.alarm(0)
        if pid is not None and not reaped:
            os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
        parent.close()
        child.close()
        signal.pthread_sigmask(signal.SIG_SETMASK, blocked)


def zygote(connection: Connection) -> None:
    signal.signal(signal.SIGALRM, deadline)
    signal.signal(signal.SIGTERM, terminate)
    try:
        while (request := connection.recv()) is not None:
            try:
                status, boundaries = fork_publication(request, connection)
            except (AssertionError, EOFError, OSError) as error:
                connection.send((None, [], f"publication grandchild failed: {error!r}"))
            else:
                connection.send((status, boundaries, None))
    finally:
        connection.close()
