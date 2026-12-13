"""A scratch copy of the repository for every trial and dry run: what a trial writes goes into the copy, never into the worktree,
so a run that is killed at any point leaves `git status` as it was and no fake answer in `docs/kb`. The copy lives inside the
Git directory (the same filesystem as the worktree, out of its status): the knowledge-base folder is copied, every other tracked
or untracked file is hard-linked (nothing writes them), and `.git` is shared so the merge base and HEAD read as in the worktree.

Bead ogy-z0i4 (no decision asks it yet; the report names this).
"""

import os
import shutil
import tempfile
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
lazy from collections.abc import Generator, Mapping

from atomic_io import atomic_write_text
from git_porcelain import GitError, ls_files

from ogy.gitdirectory import git_dir
lazy from ogy.target import Target

PREFIX = "ogy-scratch-"


def _carry(source: Path, home: Path) -> None:
    """The file in the copy: a hard link, or a plain copy where the filesystem will not link."""
    home.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(source, home)
    except OSError:
        shutil.copy2(source, home)


def _git(repo: Path, root: Path) -> None:
    """The copy shares the repository's Git data: a link to a `.git` folder, a copy of a linked worktree's `.git` file."""
    here = repo / ".git"
    if here.is_dir():
        (root / ".git").symlink_to(here.resolve(), target_is_directory=True)
    elif here.is_file():
        atomic_write_text(root / ".git", here.read_text())


@contextmanager
def scratch(target: Target) -> Generator[Target]:
    """The target's repository as a scratch copy, removed on exit; a kill leaves only that folder inside the Git directory."""
    git = git_dir(target.repo)
    if git is None:
        message = f"{target.repo} is not a Git repository"
        raise GitError(message)
    root = Path(tempfile.mkdtemp(prefix=PREFIX, dir=git))
    try:
        base = target.repo / target.kb
        kept = {path.relative_to(target.repo).as_posix() for path in base.rglob("*") if path.is_file()} if base.is_dir() else set()
        for rel in kept:
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target.repo / rel, root / rel)
        listed = {*ls_files(target.repo, ambient=os.environ), *ls_files(target.repo, ambient=os.environ, scope="untracked")}
        for rel in sorted(listed):
            if rel not in kept and (target.repo / rel).is_file():
                _carry(target.repo / rel, root / rel)
        _git(target.repo, root)
        yield replace(target, repo=root)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def write_all(target: Target, changed: Mapping[str, str | None]) -> None:
    """`{path: text}` under the knowledge-base folder of `target`; None deletes the file."""
    base = target.repo / target.kb
    for rel, text in changed.items():
        if text is None:
            (base / rel).unlink()
        else:
            (base / rel).parent.mkdir(parents=True, exist_ok=True)
            atomic_write_text(base / rel, text)
