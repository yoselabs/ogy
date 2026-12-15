"""Parallel eval records survive Git merges (ogy-v18c4)."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest
from git_porcelain import Identity, merge, run_git
from tests.conftest import commit, init_repo

FILES = ("evals/ledger.md", "evals/metrics.md")
HEADER = "# Eval records\n\n| Eval | Result |\n|---|---|\n"
ROWS = "| first | pass |\n| second | pass |\n| third | pass |\n"


@pytest.mark.parametrize("attributes", [False, True], ids=["control", "union"])
@pytest.mark.parametrize("position", ["prepend", "append"])
def test_parallel_eval_records_merge(tmp_path: Path, attributes: bool, position: str) -> None:
    """Given two lanes adding to the same section, only the attributes keep both without conflict."""
    init_repo(tmp_path)
    source = Path(__file__).resolve().parents[1] / ".gitattributes"
    if attributes and source.is_file():
        shutil.copyfile(source, tmp_path / ".gitattributes")
    (tmp_path / "evals").mkdir()
    for name in FILES:
        (tmp_path / name).write_text(HEADER + ROWS)
    base = commit(tmp_path, "Existing eval records")

    for lane in ("left", "right"):
        run_git(tmp_path, "checkout", "-q", "-b", lane, base, ambient=os.environ)
        row = f"| {lane} | pass |\n"
        for name in FILES:
            body = row + ROWS if position == "prepend" else ROWS + row
            (tmp_path / name).write_text(HEADER + body)
        commit(tmp_path, f"Record {lane} eval")

    identity = Identity("ogy-test", "test@ogy.invalid")
    result = merge(tmp_path, "left", ambient=os.environ, author=identity, committer=identity)
    assert result.state == ("merged" if attributes else "conflict"), result
    assert set(result.conflicted) == (set() if attributes else set(FILES))
    for name in FILES:
        text = (tmp_path / name).read_text()
        if attributes:
            assert text.startswith(HEADER)
            for row in ("first", "second", "third", "left", "right"):
                assert text.count(f"| {row} | pass |\n") == 1
            assert "<<<<<<<" not in text
        else:
            assert "<<<<<<<" in text
