from __future__ import annotations

import os
import stat
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from git_porcelain import (
    GitError,
    MissingRevision,
    NotRegularFile,
    RealRepo,
    Tree,
    blob_sha,
    check_ignore,
    config_get,
    ls_files,
)

from ogy.storage.path_inspection import InspectionError, inspect_path

if TYPE_CHECKING:
    from collections.abc import Callable, Generator, Sequence

__all__ = ["GitError", "NoLookError", "NonRegularBlobError", "RevisionReader", "SnapshotUsageError", "Tree", "blob_sha"]

NETWORK_SECONDS = 5.0
_object_repositories: ContextVar[dict[Path, tuple[dict[str, str], RealRepo]] | None] = ContextVar("object_repositories", default=None)


@contextmanager
def reading_objects() -> Generator[None]:
    if _object_repositories.get() is not None:
        yield
        return
    token = _object_repositories.set({})
    try:
        yield
    finally:
        _object_repositories.reset(token)


class NoLookError(Exception):
    pass


class SnapshotUsageError(Exception):
    pass


class NonRegularBlobError(ValueError):
    pass


def repository_path(path: Path, repository: Path | None = None) -> Path:
    return Path(os.path.normpath((repository / path if repository is not None else path).absolute()))


def repository_root(start: Path, *, inspected: bool = False) -> Path:
    if not inspected:
        metadata = inspect_path(start)
        if metadata is None or not stat.S_ISDIR(metadata.st_mode):
            message = f"repository path is not a directory or does not exist: {start}"
            raise ValueError(message)
    repository = git_state(start)
    return Path(repository.run(start, "rev-parse", "--show-toplevel", pin=False).out.strip())


def configured_user_name(root: Path) -> str | None:
    try:
        return config_get(root, "user.name", ambient=os.environ)
    except GitError as error:
        message = f"Git's user.name could not be read, pass --name: {error}"
        raise ValueError(message) from error


def git_state(repository: Path) -> RealRepo:
    ambient = dict(os.environ)
    repositories = _object_repositories.get()
    if repositories is None:
        return RealRepo(repository, ambient=ambient, env={"GIT_NO_REPLACE_OBJECTS": "1"})
    found = repositories.get(repository)
    if found is None or found[0] != ambient:
        found = repositories[repository] = ambient, RealRepo(repository, ambient=ambient, env={"GIT_NO_REPLACE_OBJECTS": "1"})
    return found[1]


def unmerged_paths(repository: Path) -> frozenset[Path]:
    return frozenset(repository / name for name in git_state(repository).worktree(repository).unmerged())


def stopped_operation(repository: Path) -> str | None:
    repo = git_state(repository)
    worktree = repo.worktree(repository)
    if worktree.rebasing():
        return "rebase"
    if worktree.merging():
        return "merge"
    for name, operation in (("CHERRY_PICK_HEAD", "cherry-pick"), ("REVERT_HEAD", "revert")):
        try:
            repo.commit(name)
        except MissingRevision:
            continue
        return operation
    return None


def stopped_sides(repository: Path, operation: str) -> tuple[str, str, str]:
    repo = git_state(repository)
    head = repo.commit("HEAD")
    heads = {"merge": "MERGE_HEAD", "rebase": "REBASE_HEAD", "cherry-pick": "CHERRY_PICK_HEAD", "revert": "REVERT_HEAD"}
    other = repo.commit(heads[operation])
    base = repo.merge_base(head, other) if operation == "merge" else repo.commit(f"{other}^")
    if operation == "revert":
        base, other = other, base
    return str(base), str(head), str(other)


def read_at(repository: Path, commit: str, path: Path) -> bytes | None:
    return git_state(repository).read_regular(commit, path.relative_to(repository).as_posix())


def last_change(repository: Path, commit: str, path: Path) -> tuple[str, str, str]:
    name = path.relative_to(repository).as_posix()
    found = git_state(repository).run(repository, "log", "-1", "--format=%H%x00%an%x00%aI", commit, "--", name).out.strip()
    changed, author, at = found.split("\0")
    return changed, author, at


def one_sided(repository: Path, operation: str, path: Path) -> str | None:
    before, ours, theirs = (read_at(repository, side, path) is not None for side in stopped_sides(repository, operation))
    if before and not (ours and theirs):
        return "removed"
    return "created" if not before and ours and theirs else None


def takes_away(repository: Path, folder: Path) -> bool:
    name = folder.relative_to(repository).as_posix()
    return bool(git_state(repository).run(repository, "diff", "--name-only", "--diff-filter=D", "HEAD", "--", name).out.strip())


def index_lock(repository: Path) -> Path | None:
    directory = git_state(repository).git_dir(repository)
    lock = None if directory is None else directory / "index.lock"
    return lock if lock is not None and inspect_path(lock, follow_symlinks=False) is not None else None


def untracked_paths(repository: Path) -> frozenset[Path]:
    return frozenset(repository / name for name in ls_files(repository, ambient=os.environ, scope="untracked"))


def unstaged_paths(repository: Path) -> frozenset[Path]:
    repo = git_state(repository)
    edited = repo.run(repository, "diff", "--name-only", "-z").out.split("\0")
    return frozenset(repository / name for name in edited if name) | untracked_paths(repository)


def unaddable(repository: Path, paths: Sequence[Path]) -> list[Path]:
    tracked = frozenset(ls_files(repository, ambient=os.environ))
    names = [path.relative_to(repository).as_posix() for path in paths]
    return sorted(repository / name for name in check_ignore(repository, [n for n in names if n not in tracked], ambient=os.environ))


def event_authors(root: Path) -> dict[str, str]:
    repository = containing_repository(root)
    if repository is None:
        return {}
    repo = git_state(repository)
    folder = (root.resolve() / "history/events").relative_to(repository.resolve()).as_posix()
    log = repo.try_run(repository, "log", "--all", "--diff-filter=A", "--no-renames", "--format=%x01%an", "--name-only", "--", folder)
    found: dict[str, str] = {}
    author = ""
    for line in log.out.splitlines() if not log.rc else ():
        if line.startswith("\x01"):
            author = line.removeprefix("\x01")
        elif line.endswith(".yml"):
            found[line.rsplit("/", 1)[-1].removesuffix(".yml")] = author
    return found


def brought_together(root: Path, events: Sequence[str]) -> bool:
    repository = containing_repository(root)
    if repository is None:
        return True
    repo = git_state(repository)
    folder = (root.resolve() / "history/events").relative_to(repository.resolve()).as_posix()
    names = [f"{folder}/{key}.yml" for key in events]
    listed = repo.try_run(repository, "rev-list", "--parents", "-n", "1", "HEAD")
    parents: list[str] = [] if listed.rc else listed.out.split()[1:]
    if not parents and repo.run(repository, "rev-parse", "--is-shallow-repository").out.strip() == "true":
        return False
    held = (repo.run(repository, "ls-tree", "--name-only", parent, "--", *names).out.split() for parent in parents)
    return not any(len(found) == len(names) for found in held)


@dataclass(frozen=True)
class RevisionReader:
    root: Path
    requested: str
    commit: str
    _repository: RealRepo

    @classmethod
    def open(cls, revision: str, *, targets: Sequence[Path] = (), start: Path | None = None) -> RevisionReader:
        cwd = Path.cwd() if start is None else start
        root = repository_root(cwd)
        if any(not target.is_relative_to(root) for target in targets):
            message = f"snapshot target outside repository: {targets[0]}"
            raise SnapshotUsageError(message)
        return cls.at_root(revision, root=root)

    @classmethod
    def at_root(cls, revision: str, *, root: Path) -> RevisionReader:
        repository = git_state(root)
        try:
            commit = str(repository.commit(revision))
        except MissingRevision as error:
            exists = repository.try_run(root, "rev-parse", "--verify", "--end-of-options", revision)
            if exists.rc:
                message = f"revision unavailable: {revision}"
                raise ValueError(message) from error
            message = f"revision must name a commit: {revision}"
            raise SnapshotUsageError(message) from error
        return cls(root, revision, commit, repository)

    def require_directory(self, tree: Tree, path: Path) -> None:
        for length in range(1, len(path.parts) + 1):
            prefix = Path(*path.parts[:length]).as_posix()
            item = tree.files.get(prefix)
            if item is not None and item[0] != "040000":
                message = (
                    f"snapshot directory {prefix} is not a tree (mode {item[0]}) "
                    f"at requested revision {self.requested} (commit {self.commit})"
                )
                raise ValueError(message)

    def tree(self) -> Tree:
        tree = self._repository.tree(self.commit)
        if tree is None:
            message = f"revision unavailable: {self.requested}"
            raise ValueError(message)

        def batch(paths: Sequence[str]) -> list[bytes | None]:
            try:
                contents = self.regular_contents(paths)
            except NotRegularFile as error:
                message = (
                    f"snapshot file {error.path} is not a regular blob (mode {error.mode}) "
                    f"at requested revision {self.requested} (commit {self.commit})"
                )
                raise NonRegularBlobError(message) from error
            return [contents[path] for path in paths]

        def read(path: str) -> bytes | None:
            return batch([path])[0]

        return Tree(tree.sha, lambda: tree.files, read, batch=batch)

    def regular_contents(self, paths: Sequence[str]) -> dict[str, bytes | None]:
        contents: dict[str, bytes | None] = (
            {} if _object_repositories.get() is None else self._repository.memo(("ogy-regular", self.commit), dict)
        )
        missing = [path for path in paths if path not in contents]
        if missing:
            contents.update(self._repository.read_regular_many(self.commit, missing))
        return {path: contents[path] for path in paths}


def containing_repository(root: Path) -> Path | None:
    start = root
    while True:
        try:
            return repository_root(start, inspected=True)
        except GitError as error:
            if error.output.startswith(
                (
                    "fatal: not a git repository (or any of the parent directories): .git",
                    "fatal: not a git repository (or any parent up to mount point ",
                )
            ):
                return None
            if inspect_path(start, follow_symlinks=False) is None and start != start.parent:
                start = start.parent
                continue
            raise


def head_event_files(root: Path, repository: Path | None) -> dict[Path, bytes]:
    owner = containing_repository(root)
    if repository is not None and owner is None:
        message = f"storage repository unavailable for {root}"
        raise ValueError(message)
    repository = owner
    if repository is None:
        return {}
    try:
        if not root.is_relative_to(repository):
            message = f"snapshot target outside repository: {root}"
            raise SnapshotUsageError(message)
        reader = RevisionReader.at_root("HEAD", root=repository)
    except InspectionError:
        raise
    except ValueError:
        repo = git_state(repository)
        symbolic = repo.try_run(repository, "symbolic-ref", "-q", "HEAD")
        if not symbolic.rc:
            exists = repo.try_run(repository, "show-ref", "--verify", "--quiet", symbolic.out.strip())
            if exists.rc == 1:
                return {}
        raise
    return committed_files(reader, root, "history/events")


def committed_files(reader: RevisionReader, root: Path, folder: str, wanted: Callable[[str], bool] = lambda _: True) -> dict[Path, bytes]:
    tree = reader.tree()
    relative = root.relative_to(reader.root)
    prefix = (relative / folder).as_posix() + "/"
    paths = [path for path in tree.files if path.startswith(prefix) and path.endswith(".yml") and wanted(Path(path).stem)]
    result: dict[Path, bytes] = {}
    for path, content in tree.read_many(paths).items():
        if content is None:
            message = f"committed file unavailable: {path}"
            raise ValueError(message)
        result[root / Path(path).relative_to(relative)] = content
    return result


@dataclass(frozen=True)
class RemoteMain:
    """The main branch as the remote has it now: its default branch, whatever its name."""

    remote: str
    branch: str
    reader: RevisionReader
    merged: bool
    others: bool
    shallow: bool


def asked_remote(repo: RealRepo, root: Path, remotes: Sequence[str]) -> str:
    branch = repo.try_run(root, "symbolic-ref", "--quiet", "--short", "HEAD").out.strip()
    tracked = repo.try_run(root, "config", "--get", f"branch.{branch}.remote").out.strip() if branch else ""
    remote = tracked if tracked in remotes else remotes[0] if len(remotes) == 1 else "origin"
    if remote not in remotes:
        message = "no remote" if not remotes else "several remotes, none tracked and none named origin"
        raise NoLookError(message)
    return remote


def unprompted(root: Path) -> RealRepo:
    env = {"GIT_NO_REPLACE_OBJECTS": "1", "GIT_ASKPASS": "", "SSH_ASKPASS_REQUIRE": "never", "GCM_INTERACTIVE": "never"}
    own_ssh = RealRepo(root, ambient=os.environ).try_run(root, "config", "--get", "core.sshCommand").out.strip()
    if own_ssh and "GIT_SSH_COMMAND" not in os.environ:
        env["GIT_SSH_COMMAND"] = own_ssh
    return RealRepo(root, ambient=os.environ, env=env)


def remote_main(start: Path) -> RemoteMain:
    root = containing_repository(start)
    if root is None:
        message = "not in a Git repository"
        raise NoLookError(message)
    repo = unprompted(root)
    remotes = repo.run(root, "remote").out.split()
    remote = asked_remote(repo, root, remotes)
    try:
        advertised = repo.run(root, "ls-remote", "--symref", "--", remote, "HEAD", timeout=NETWORK_SECONDS).out
        rows = [line.split("\t") for line in advertised.splitlines()]
        head = next((name.removeprefix("ref: ") for name, of in rows if of == "HEAD" and name.startswith("ref: ")), None)
        tip = next((name for name, of in rows if of == "HEAD" and not name.startswith("ref: ")), None)
        if head is None or tip is None:
            message = f"{remote} has no main branch"
            raise NoLookError(message)
        branch = head.removeprefix("refs/heads/")
        tracking = f"refs/remotes/{remote}/{branch}"
        if repo.try_run(root, "rev-parse", "--verify", "--quiet", tracking).out.strip() != tip:
            flags = ("--quiet", "--no-tags", "--no-recurse-submodules", "--no-write-fetch-head", "--refmap=")
            repo.run(root, "fetch", *flags, "--", remote, f"+{head}:{tracking}", timeout=NETWORK_SECONDS)
    except GitError as error:
        message = f"{remote} did not answer"
        raise NoLookError(message) from error
    reader = RevisionReader.open(tracking, start=root)
    merged = not repo.try_run(root, "merge-base", "--is-ancestor", reader.commit, "HEAD").rc
    shallow = repo.run(root, "rev-parse", "--is-shallow-repository").out.strip() == "true"
    return RemoteMain(remote, branch, reader, merged, len(remotes) > 1, shallow)
