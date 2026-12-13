"""Git validates repository discovery before ogy stores locks, rounds or scratch copies."""

import os
from pathlib import Path

from git_porcelain import RealRepo


def git_dir(repo: Path) -> Path | None:
    """The enclosing checkout's real Git directory, including a linked worktree's own directory."""
    found = RealRepo(repo, ambient=os.environ).try_run(repo, "rev-parse", "--absolute-git-dir")
    if found.rc != 0:
        return None
    directory = Path(found.out.strip())
    return directory if directory.is_dir() else None
