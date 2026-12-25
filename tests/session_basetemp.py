"""Each pytest session owns its temporary root (ogy-ujz27).

pytest's default root is the shared, numbered `/tmp/pytest-of-<user>/pytest-N`, and every session prunes the numbered folders older
than its own: a second session, started while the first still runs, deletes the first one's live `popen-gw*` and test folders
(ENOTEMPTY, FileNotFoundError). A fresh folder per session, removed by the session that made it, leaves nothing shared to prune.
xdist workers get theirs from the controller, nested inside it, so only the controller makes one.
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

import pytest

PREFIX = "pytest-ogy-"
OWN = pytest.StashKey[Path]()


@pytest.hookimpl(tryfirst=True)  # before pytest's own tmpdir plugin reads the option
def pytest_configure(config: pytest.Config) -> None:
    if config.option.basetemp is None:
        root = Path(tempfile.mkdtemp(prefix=PREFIX))
        config.option.basetemp = root
        config.stash[OWN] = root


def pytest_unconfigure(config: pytest.Config) -> None:
    root = config.stash.get(OWN, None)
    if root is not None:
        shutil.rmtree(root, ignore_errors=True)
