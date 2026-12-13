"""The v3 boundary for immutable Git reads, including lazy and batch blob reads."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from git_porcelain import GitError, MissingRevision, NotRegularFile, RealRepo, Tree, blob_sha, unsafe_repo_path

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["GitError", "NonRegularBlobError", "RevisionReader", "SnapshotUsageError", "Tree", "blob_sha", "inspectable_path"]


class SnapshotUsageError(Exception):
    """The requested revision or target cannot identify a commit snapshot."""


class NonRegularBlobError(ValueError):
    """A historical file read was refused before decoding."""


def repository_root(start: Path) -> Path:
    """Discover a validated work tree from a directory, never from ambient Git overrides."""
    if not start.is_dir():
        message = f"repository path is not a directory or does not exist: {start}"
        raise ValueError(message)
    repository = RealRepo(start, ambient=os.environ, env={"GIT_NO_REPLACE_OBJECTS": "1"})
    return Path(repository.run(start, "rev-parse", "--show-toplevel", pin=False).out.strip())


def inspectable_path(path: str) -> bool:
    """Repository inspection excludes metadata aliases and ogy's credential paths."""
    return not unsafe_repo_path(path) and not any(
        part in {".ssh", ".aws", "tokens", ".tokens", "keychain", "keychains"}
        or (part.startswith(".env") and part not in {".env.example", ".env.sample"})
        for part in Path(path).parts
    )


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
