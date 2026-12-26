"""The v3 boundary with Git: immutable reads, the state of an unfinished merge, and staging the files ogy wrote."""

from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from git_porcelain import GitError, MissingRevision, NotRegularFile, RealRepo, Tree, blob_sha, config_get

from ogy.storage.path_inspection import InspectionError, inspect_path

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

__all__ = ["GitError", "NoLookError", "NonRegularBlobError", "RevisionReader", "SnapshotUsageError", "Tree", "blob_sha"]

# Each of the two calls that reach the network (where main is, then the fetch) is cut off after this long.
NETWORK_SECONDS = 5.0


class NoLookError(Exception):
    """Why the remote's main branch could not be looked at, in a few words."""


class SnapshotUsageError(Exception):
    """The requested revision or target cannot identify a commit snapshot."""


class NonRegularBlobError(ValueError):
    """A historical file read was refused before decoding."""


def repository_path(path: Path, repository: Path | None = None) -> Path:
    """A lexical repository address, unaffected by the checkout's symlink targets."""
    return Path(os.path.normpath((repository / path if repository is not None else path).absolute()))


def repository_root(start: Path, *, inspected: bool = False) -> Path:
    """Discover a validated work tree from a directory, never from ambient Git overrides."""
    if not inspected:
        metadata = inspect_path(start)
        if metadata is None or not stat.S_ISDIR(metadata.st_mode):
            message = f"repository path is not a directory or does not exist: {start}"
            raise ValueError(message)
    repository = RealRepo(start, ambient=os.environ, env={"GIT_NO_REPLACE_OBJECTS": "1"})
    return Path(repository.run(start, "rev-parse", "--show-toplevel", pin=False).out.strip())


def configured_user_name(root: Path) -> str | None:
    """Git's `user.name` as a commit made in `root` would take it from config; None when unset."""
    try:
        return config_get(root, "user.name", ambient=os.environ)
    except GitError as error:
        message = f"Git's user.name could not be read, pass --name: {error}"
        raise ValueError(message) from error


# The operations that stop on a conflict, each with its pseudo-ref and the command that goes on with it.
STOPPED = (("CHERRY_PICK_HEAD", "git cherry-pick --continue"), ("REVERT_HEAD", "git revert --continue"))


def unmerged_paths(repository: Path) -> frozenset[Path]:
    """The files Git stopped on, whatever operation left them."""
    worktree = RealRepo(repository, ambient=os.environ).worktree(repository)
    return frozenset(repository / name for name in worktree.unmerged())


def stage_written(repository: Path, paths: Sequence[Path]) -> None:
    """Stage exactly these files; nothing else in the index moves."""
    RealRepo(repository, ambient=os.environ).worktree(repository).stage([path.relative_to(repository).as_posix() for path in paths])


def continuing_command(repository: Path) -> str:
    """What the person runs once nothing is unmerged."""
    repo = RealRepo(repository, ambient=os.environ)
    if repo.worktree(repository).rebasing():
        return "git rebase --continue"
    for name, command in STOPPED:
        try:
            repo.commit(name)
        except MissingRevision:
            continue
        return command
    return "git commit"


@dataclass(frozen=True)
class RevisionReader:
    root: Path
    requested: str
    commit: str
    _repository: RealRepo

    @classmethod
    def open(cls, revision: str, *, targets: Sequence[Path] = (), start: Path | None = None) -> RevisionReader:
        cwd = Path.cwd() if start is None else start
        # The same environment is retained by all lazy readers; never change the process environment.
        root = repository_root(cwd)
        if any(not target.is_relative_to(root) for target in targets):
            message = f"snapshot target outside repository: {targets[0]}"
            raise SnapshotUsageError(message)
        repository = RealRepo(root, ambient=os.environ, env={"GIT_NO_REPLACE_OBJECTS": "1"})
        try:
            commit = str(repository.commit(revision))
        except MissingRevision as error:
            # 0.32.1 has no typed object-existence probe: preserve missing vs non-commit diagnostics here.
            exists = repository.try_run(root, "rev-parse", "--verify", "--end-of-options", revision)
            if exists.rc:
                message = f"revision unavailable: {revision}"
                raise ValueError(message) from error
            message = f"revision must name a commit: {revision}"
            raise SnapshotUsageError(message) from error
        return cls(root, revision, commit, repository)

    def require_directory(self, tree: Tree, path: Path) -> None:
        """Reject a non-tree directory or ancestor using the immutable tree's modes."""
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
        """Return a guarded tree bound to the resolved commit, never a checkout or replacement."""
        tree = self._repository.tree(self.commit)
        if tree is None:
            message = f"revision unavailable: {self.requested}"
            raise ValueError(message)

        def batch(paths: Sequence[str]) -> list[bytes | None]:
            try:
                contents = self._repository.read_regular_many(self.commit, paths)
            except NotRegularFile as error:
                message = (
                    f"snapshot file {error.path} is not a regular blob (mode {error.mode}) "
                    f"at requested revision {self.requested} (commit {self.commit})"
                )
                raise NonRegularBlobError(message) from error
            return [contents[path] for path in paths]

        def read(path: str) -> bytes | None:
            return batch([path])[0]

        # Tree consumers retain immutable mode/SHA metadata; shelf owns regular-file reads.
        return Tree(tree.sha, lambda: tree.files, read, batch=batch)


def containing_repository(root: Path) -> Path | None:
    """Discover the base's repository even when its caller is outside it."""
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
    """HEAD is an integrity anchor, not a second reservation database."""
    owner = containing_repository(root)
    if repository is not None and owner is None:
        message = f"storage repository unavailable for {root}"
        raise ValueError(message)
    repository = owner
    if repository is None:
        return {}
    try:
        reader = RevisionReader.open("HEAD", targets=(root,), start=repository)
    except InspectionError:
        raise
    except ValueError:
        repo = RealRepo(repository, ambient=os.environ, env={"GIT_NO_REPLACE_OBJECTS": "1"})
        symbolic = repo.try_run(repository, "symbolic-ref", "-q", "HEAD")
        if not symbolic.rc:
            exists = repo.try_run(repository, "show-ref", "--verify", "--quiet", symbolic.out.strip())
            if exists.rc == 1:
                return {}  # A genuinely unborn branch has no committed events yet.
        raise
    return committed_files(reader, root, "history/events")


def committed_files(reader: RevisionReader, root: Path, folder: str, wanted: Callable[[str], bool] = lambda _: True) -> dict[Path, bytes]:
    """The `.yml` files under `folder` of the base `root` in the reader's commit; `wanted` picks by file stem."""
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
    merged: bool  # HEAD already holds it, so main has nothing this checkout lacks
    others: bool  # there are more remotes, and they were not asked
    shallow: bool  # this clone lacks old commits, so a merge needs them fetched first


def asked_remote(repo: RealRepo, root: Path, remotes: Sequence[str]) -> str:
    """The remote the current branch tracks, else the only one there is, else `origin`."""
    branch = repo.try_run(root, "symbolic-ref", "--quiet", "--short", "HEAD").out.strip()
    tracked = repo.try_run(root, "config", "--get", f"branch.{branch}.remote").out.strip() if branch else ""
    remote = tracked if tracked in remotes else remotes[0] if len(remotes) == 1 else "origin"
    if remote not in remotes:
        message = "no remote" if not remotes else "several remotes, none tracked and none named origin"
        raise NoLookError(message)
    return remote


def unprompted(root: Path) -> RealRepo:
    """A repository whose Git calls never ask a person anything; stored credentials and keys still work."""
    # An empty GIT_ASKPASS also silences `core.askPass` and SSH_ASKPASS. shelf turns terminal prompts off and, by default,
    # sets ssh's BatchMode through GIT_SSH_COMMAND, which would hide the user's own `core.sshCommand`: that one is kept.
    env = {"GIT_NO_REPLACE_OBJECTS": "1", "GIT_ASKPASS": "", "SSH_ASKPASS_REQUIRE": "never", "GCM_INTERACTIVE": "never"}
    own_ssh = RealRepo(root, ambient=os.environ).try_run(root, "config", "--get", "core.sshCommand").out.strip()
    if own_ssh and "GIT_SSH_COMMAND" not in os.environ:
        env["GIT_SSH_COMMAND"] = own_ssh
    return RealRepo(root, ambient=os.environ, env=env)


def remote_main(start: Path) -> RemoteMain:
    """Ask the remote where its main is and fetch it if it moved: only the remote-tracking ref changes."""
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
            # The empty refmap and no tags keep a configured refspec from writing any other ref.
            flags = ("--quiet", "--no-tags", "--no-recurse-submodules", "--no-write-fetch-head", "--refmap=")
            repo.run(root, "fetch", *flags, "--", remote, f"+{head}:{tracking}", timeout=NETWORK_SECONDS)
    except GitError as error:
        message = f"{remote} did not answer"
        raise NoLookError(message) from error
    reader = RevisionReader.open(tracking, start=root)
    merged = not repo.try_run(root, "merge-base", "--is-ancestor", reader.commit, "HEAD").rc
    shallow = repo.run(root, "rev-parse", "--is-shallow-repository").out.strip() == "true"
    return RemoteMain(remote, branch, reader, merged, len(remotes) > 1, shallow)
