"""Report controller and reaped worker CPU once, after xdist has shut down."""

from __future__ import annotations

import os
import sys
import time
from dataclasses import dataclass

import pytest


@dataclass(frozen=True)
class Started:
    wall: float
    cpu: os.times_result


STARTED = pytest.StashKey[Started]()


def pytest_sessionstart(session: pytest.Session) -> None:
    session.config.stash[STARTED] = Started(time.monotonic(), os.times())


@pytest.hookimpl(trylast=True)
def pytest_unconfigure(config: pytest.Config) -> None:
    if STARTED not in config.stash:
        return  # --help and collection setup errors may never start a session.
    started = config.stash[STARTED]
    finished = os.times()
    user = finished.user + finished.children_user - started.cpu.user - started.cpu.children_user
    system = finished.system + finished.children_system - started.cpu.system - started.cpu.children_system
    sys.stdout.write(f"ogy-test-time: tests wall {time.monotonic() - started.wall:.3f}s, cpu user {user:.3f}s sys {system:.3f}s\n")
