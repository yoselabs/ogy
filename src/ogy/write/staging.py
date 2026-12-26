"""The one place ogy changes Git's index, and only for files it wrote. `resolve` always stages; every other write stages while
a merge, rebase, cherry-pick or revert is stopped, so that aborting it takes the write away. Whether staging can work is asked
before anything is written."""

from __future__ import annotations

import os
from enum import Enum
from typing import TYPE_CHECKING

from git_porcelain import GitError, RealRepo

from ogy.storage.git_reader import (
    containing_repository,
    index_lock,
    stopped_operation,
    unaddable,
    unmerged_paths,
    unstaged_paths,
)
from ogy.storage.path_inspection import inspect_path
from ogy.storage.publication_journal import ReloadRefusedError

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path
    from typing import NoReturn


class Stage(Enum):
    ALWAYS = "always"
    WHILE_STOPPED = "while stopped"


def refuse(reason: str) -> NoReturn:
    message = f"{reason}; nothing was written"
    raise ReloadRefusedError(message)


def index_for(root: Path, paths: Sequence[Path], when: Stage) -> Path | None:
    """The repository to stage `paths` in once written, or none when this write stages nothing."""
    try:
        repository = containing_repository(root)
        if repository is None:
            return None
        stopped = stopped_operation(repository)
        if when is Stage.WHILE_STOPPED and stopped is None:
            return None
        if (lock := index_lock(repository)) is not None:
            refuse(f"Git cannot stage while {lock} exists: let the other Git command finish, or delete the file if none runs")
        if ignored := unaddable(repository, paths):
            refuse(f"Git ignores {', '.join(map(str, ignored))} and would not stage it")
        if stopped is not None:
            held = unstaged_paths(repository) - unmerged_paths(repository)
            if edited := sorted(path for path in paths if path in held and inspect_path(path) is not None):
                refuse(
                    f"{', '.join(map(str, edited))} holds changes Git has not staged, which `git {stopped} --abort` would then"
                    " lose: git add it, or set it aside, then run this again"
                )
    except (OSError, GitError) as error:
        refuse(f"Git could not be asked whether it can stage ({error})")
    return repository


def stage(repository: Path, paths: Sequence[Path]) -> None:
    """Stage exactly these files; a refusal by Git is a refusal of the whole write."""
    worktree = RealRepo(repository, ambient=os.environ).worktree(repository)
    try:
        worktree.stage([path.relative_to(repository).as_posix() for path in paths])
    except GitError as error:
        message = f"what was written could not be staged, so it was taken back ({error})"
        raise ReloadRefusedError(message) from error


def left_in_git(root: Path) -> str:
    """What the person still does in Git after a settlement; empty outside a repository."""
    try:
        repository = containing_repository(root)
        if repository is None:
            return ""
        operation = stopped_operation(repository)
        command = "git commit" if operation in {None, "merge"} else f"git {operation} --continue"
        left = sorted(str(path.relative_to(repository)) for path in unmerged_paths(repository))
    except (OSError, ValueError, GitError) as error:
        return f"staged what was written; Git could not be asked what is left ({error})"
    if left:
        return f"staged what was written; next: fix by hand and git add {', '.join(left)}; then {command}"
    return f"staged what was written; next: {command}"
