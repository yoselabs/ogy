"""Hard-stop publication children forked by one single-threaded spawned helper per test."""

from __future__ import annotations

import fcntl
import os
import signal
import sys
import tempfile
import time
import traceback
from contextlib import contextmanager, suppress
from multiprocessing import get_context
from pathlib import Path
lazy from collections.abc import Generator
lazy from multiprocessing.connection import Connection

import pytest
from tests.v3_records import fixture_event

from ogy.adapters.cli import run
from ogy.entries.model import Value, record_data
from ogy.review.inspections import fingerprint
from ogy.storage import publication_recovery
from ogy.storage.snapshot import base_path, load
from ogy.storage.storage import read_baseline
from ogy.write import mutations, publication
from ogy.write.writer import save_batch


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


def descriptor_path(fd: int) -> Path:
    """The resolved path an open descriptor names: `/proc` on Linux, `F_GETPATH` where it exists (macOS has no `/proc`)."""
    if hasattr(fcntl, "F_GETPATH"):
        return Path(os.fsdecode(fcntl.fcntl(fd, fcntl.F_GETPATH, b"\0" * 1024).split(b"\0", 1)[0]))
    return Path(f"/proc/self/fd/{fd}").readlink()


def publication_boundaries(root, stop, connection):
    """Observe file creation, partial writes and every durable recovery operation."""
    root = root.resolve()  # a descriptor names the resolved path; macOS temporary folders sit behind /var -> /private/var
    journal = publication_recovery.journal_path(root)
    boundaries = []

    def boundary(kind, target, dir_fd=None):
        if isinstance(target, int):
            target = descriptor_path(target)
        path = Path(target)
        if dir_fd is not None and not path.is_absolute():
            path = descriptor_path(dir_fd) / path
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
        self.closed = False

    def start(self) -> None:
        self.process.start()
        self.child.close()

    @contextmanager
    def running(self) -> Generator[PublicationZygote]:
        try:
            self.start()
            yield self
        finally:
            self.close()

    def close(self) -> None:
        if self.closed:
            return
        try:
            if self.process.pid is not None:
                try:
                    if self.process.is_alive():
                        self.connection.send(None)
                except BrokenPipeError, EOFError, OSError:
                    pass
                self.process.join(31)
                if self.process.is_alive():
                    self.process.terminate()
                    self.process.join(1)
                if self.process.is_alive():
                    self.process.kill()
                    self.process.join(1)
        finally:
            self.connection.close()
            self.child.close()
            self.process.close()
            self.closed = True

    def run_interruption(
        self, root: Path, events: dict[str, Value], content: dict[str, Value], stop: int = 0, *, recovering: bool = False
    ) -> tuple[int, list[tuple[str, str]]]:
        try:
            self.connection.send((root, events, content, stop, recovering))
            assert self.connection.poll(35), "publication helper did not report within 35 seconds"
            status, boundaries, failure = self.connection.recv()
        except (EOFError, OSError) as error:
            self.process.join(30)
            message = f"publication helper crashed (exitcode {self.process.exitcode})"
            raise AssertionError(message) from error
        assert failure is None, failure
        assert status in (0, 73), f"publication grandchild failed (exitcode {status})"
        return status, boundaries


def publication_deadline() -> float:
    return time.monotonic() + 30


def reap(pid: int, deadline: float) -> int:
    assert pid > 0
    while True:
        waited, status = os.waitpid(pid, os.WNOHANG)
        if waited == pid:
            return status
        if time.monotonic() >= deadline:
            os.kill(pid, signal.SIGKILL)
            return os.waitpid(pid, 0)[1]
        time.sleep(0.001)


def fork_publication(
    request: tuple[Path, dict[str, Value], dict[str, Value], int, bool], connection: Connection
) -> tuple[int, list[tuple[str, str]]]:
    root, events, content, stop, recovering = request
    parent, child = get_context("spawn").Pipe(duplex=False)
    try:
        pid = os.fork()
        if pid == 0:
            code = 1
            try:
                parent.close()
                connection.close()
                for signum in (signal.SIGTERM, signal.SIGINT, signal.SIGALRM):
                    signal.signal(signum, signal.SIG_DFL)
                signal.alarm(60)
                interrupted_publication(root, events, content, stop, child, recovering=recovering)
                code = 0
            finally:
                try:
                    if error := sys.exception():
                        traceback.print_exception(error)
                finally:
                    os._exit(code)
        assert pid > 0
        deadline = time.monotonic() + 30
        boundaries = []
        try:
            child.close()
            deadline = publication_deadline()
            if parent.poll(max(0, deadline - time.monotonic())):
                with suppress(EOFError):
                    boundaries = parent.recv()
        finally:
            status = reap(pid, deadline)
        exitcode = os.waitstatus_to_exitcode(status)
        return (exitcode if exitcode >= 0 else 128 - exitcode), boundaries
    finally:
        parent.close()
        child.close()


def zygote(connection: Connection) -> None:
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        while True:
            try:
                request = connection.recv()
            except EOFError:
                break
            if request is None:
                break
            try:
                status, boundaries = fork_publication(request, connection)
            except (AssertionError, EOFError, OSError) as error:
                connection.send((None, [], f"publication grandchild failed: {error!r}"))
            else:
                connection.send((status, boundaries, None))
    finally:
        connection.close()


def interrupt_command_after_undo(argv):
    """Stop a real command after durable undo, as the publication boundary helper does."""
    retain = publication.retain_undo

    def retaining(*args, **kwargs):
        retain(*args, **kwargs)
        os._exit(73)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(publication, "retain_undo", retaining)
        run(argv)
