"""Report controller and reaped worker CPU once, after xdist has shut down."""

from __future__ import annotations

import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import pytest

OWNER = "OGY_PYTEST_TIMING_OWNER"


@dataclass(frozen=True)
class Started:
    wall: float
    cpu: os.times_result
    epoch_ns: int
    run: str


STARTED = pytest.StashKey[Started]()


def pytest_sessionstart(session: pytest.Session) -> None:
    # Inherited by xdist/subprocesses, and visible to pytester's inline sessions.
    if OWNER in os.environ or hasattr(session.config, "workerinput") or session.config.option.collectonly:
        return
    epoch_ns = time.time_ns()
    run = f"{os.getpid()}-{epoch_ns}"
    os.environ[OWNER] = run
    session.config.stash[STARTED] = Started(time.monotonic(), os.times(), epoch_ns, run)


@pytest.hookimpl(trylast=True)
def pytest_unconfigure(config: pytest.Config) -> None:
    if STARTED not in config.stash:
        return  # Nested sessions, --help and collection setup errors write nothing.
    started = config.stash[STARTED]
    finished = os.times()
    user = finished.user + finished.children_user - started.cpu.user - started.cpu.children_user
    system = finished.system + finished.children_system - started.cpu.system - started.cpu.children_system
    wall = time.monotonic() - started.wall
    record = {
        "run": started.run,
        "started_ns": started.epoch_ns,
        "finished_ns": time.time_ns(),
        "wall": wall,
        "user": user,
        "system": system,
    }
    if directory := os.environ.get("GATE_DETAIL_DIR"):
        record["gate_run"] = Path(directory).name
    directory = config.rootpath / ".cache/pytest-timing"
    try:
        directory.mkdir(parents=True, exist_ok=True)
        temporary = directory / f"{started.run}.tmp"
        temporary.write_text(json.dumps(record) + "\n", encoding="utf-8")
        temporary.replace(directory / f"{started.run}.json")
    except OSError:
        sys.stdout.write("ogy-test-time: timing warning: could not publish timing record\n")
    finally:
        if os.environ.get(OWNER) == started.run:
            del os.environ[OWNER]
    sys.stdout.write(f"ogy-test-time: tests wall {wall:.3f}s, cpu user {user:.3f}s sys {system:.3f}s\n")
