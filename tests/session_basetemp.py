from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

import pytest

PREFIX = "pytest-ogy-"
OWN = pytest.StashKey[Path]()


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config: pytest.Config) -> None:
    if config.option.basetemp is None:
        root = Path(tempfile.mkdtemp(prefix=PREFIX))
        config.option.basetemp = root
        config.stash[OWN] = root


def pytest_unconfigure(config: pytest.Config) -> None:
    root = config.stash.get(OWN, None)
    if root is not None:
        shutil.rmtree(root, ignore_errors=True)
