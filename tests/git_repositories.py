"""Repository setup shared by tests of either implementation."""

import os
lazy from pathlib import Path

from git_porcelain import run_git


def init_repo(root: Path, branch: str = "main") -> Path:
    """Create an empty repository under the isolated Git environment, with hooks available locally."""
    run_git(root, "init", "-q", "-b", branch, ambient=os.environ)
    return root
