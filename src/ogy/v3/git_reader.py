"""The v3 boundary for immutable Git reads, including lazy and batch blob reads."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from git_porcelain import GitError, GitUnavailable, MissingRevision, RealRepo, Tree, blob_sha, unsafe_repo_path
from git_porcelain.real_parse import parse_cat_file_object_outcomes, parse_cat_file_tree_outcomes, parse_ls_tree, parse_ls_tree_root

if TYPE_CHECKING:
    from collections.abc import Sequence

    from git_porcelain import Sha

__all__ = ["GitError", "NonRegularBlobError", "RevisionReader", "SnapshotUsageError", "Tree", "blob_sha"]

type Ancestors = dict[str, dict[str, tuple[str, Sha]] | GitUnavailable]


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


def nonregular_mode(tree: Tree, path: str, ancestors: Ancestors) -> str | GitUnavailable | None:
    root = ancestors.get("")
    if isinstance(root, GitUnavailable):
        return root
    for parent in (*reversed(Path(path).parents), Path(path)):
        item = tree.files.get(parent.as_posix())
        modes = {"100644", "100755"} if parent == Path(path) else {"040000"}
        if item is not None and item[0] not in modes:
            return item[0]
        if item is not None and parent != Path(path):
            failure = ancestors.get(item[1])
            if isinstance(failure, GitUnavailable):
                return failure
    return None


def complete_files(listing: str, commit: str, ancestors: Ancestors) -> dict[str, tuple[str, Sha]]:
    """Index directories once; defer their integrity failures to the guarded read."""
    if not listing.endswith("\0"):
        return parse_ls_tree(listing, commit)
    leaves = []
    roots = []
    directories: dict[str, tuple[str, Sha]] = {}
    for record in listing[:-1].split("\0"):
        meta, tab, path = record.partition("\t")
        if not tab:
            return parse_ls_tree(listing, commit)
        if "/" not in path:
            roots.append(record + "\0")
        fields = meta.split(" ")
        if len(fields) == 3 and fields[0] in {"040000", "40000"}:
            # Directory duplicates are checked by the raw ancestor parser in input order.
            directories.update(parse_ls_tree(record + "\0", commit))
        else:
            leaves.append(record + "\0")
    files = parse_ls_tree("".join(leaves), commit)
    try:
        ancestors[""] = parse_ls_tree_root("".join(roots), commit)
    except GitUnavailable as error:
        ancestors[""] = error
    return directories | files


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

        def listing() -> dict[str, tuple[str, Sha]]:
            done = self._repository.run(self.root, "ls-tree", "-r", "-t", "-z", tree.sha)
            return complete_files(done.raw.decode("utf-8", "surrogateescape"), self.commit, ancestors)

        metadata = Tree(tree.sha, listing, tree.read)
        ancestors: Ancestors = {}

        def batch(paths: Sequence[str]) -> list[bytes | None]:
            return self._read_many(metadata, paths, ancestors)

        def read(path: str) -> bytes | None:
            return batch([path])[0]

        # Keep the existing leaf-only public listing; directory metadata belongs to the guard.
        return Tree(tree.sha, lambda: {path: item for path, item in metadata.files.items() if item[0] != "040000"}, read, batch=batch)

    def _validate_ancestors(self, tree: Tree, paths: Sequence[str], ancestors: Ancestors) -> None:
        names = list(
            dict.fromkeys(
                item[1]
                for path in paths
                for parent in Path(path).parents
                if (item := tree.files.get(parent.as_posix())) is not None and item[0] == "040000" and item[1] not in ancestors
            )
        )
        if isinstance(ancestors.get(""), GitUnavailable):
            return
        if names:
            done = self._repository.run(self.root, "cat-file", "--batch", stdin="".join(f"{oid}\n" for oid in names))
            ancestors.update(parse_cat_file_tree_outcomes(done.raw, names))

    def _read_many(self, tree: Tree, paths: Sequence[str], ancestors: Ancestors) -> list[bytes | None]:
        # Shelf validates every path before mode checks; a later unsafe name wins.
        for path in paths:
            if why := unsafe_repo_path(path):
                raise ValueError(why)
        # ls-tree normalizes raw modes; shelf's tree parser must still see ancestor bytes.
        self._validate_ancestors(tree, paths, ancestors)
        readable: list[str] = []
        refusal: NonRegularBlobError | GitUnavailable | None = None
        for path in paths:
            if mode := nonregular_mode(tree, path, ancestors):
                refusal = (
                    mode
                    if isinstance(mode, GitUnavailable)
                    else NonRegularBlobError(
                        f"snapshot file {path} is not a regular blob (mode {mode}) "
                        f"at requested revision {self.requested} (commit {self.commit})"
                    )
                )
                break
            if path in tree.files:
                readable.append(path)
        names = list(dict.fromkeys(tree.files[path][1] for path in readable))
        contents: dict[str, bytes | GitUnavailable] = {}
        if names:
            done = self._repository.run(self.root, "cat-file", "--batch", stdin="".join(f"{oid}\n" for oid in names))
            contents = parse_cat_file_object_outcomes(done.raw, names, b"blob")
        result = []
        for path in readable:
            content = contents[tree.files[path][1]]
            if isinstance(content, GitUnavailable):
                raise content
            result.append(content)
        if refusal is not None:
            raise refusal
        found = dict(zip(readable, result, strict=True))
        return [found.get(path) for path in paths]
