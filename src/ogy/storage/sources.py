"""Where the bytes of a base's files are: the folder as it stands, or a Git commit. Keyed by the name below the base."""

from __future__ import annotations

import os
import stat
from dataclasses import dataclass
lazy from pathlib import Path

from ogy.entries.model import KINDS
from ogy.events.history_keys import HISTORY_DIRECTORY
from ogy.storage.git_reader import GitError, RevisionReader
from ogy.storage.path_inspection import base_path, classify_root, discovery_error, inspect_path, read_document, refuse_legacy
from ogy.storage.yaml_format import YAML


@dataclass(frozen=True)
class WorktreeSource:
    """`base.yml` and the documents under `root`, contained in `repository` when there is one; `at` reads them from a commit."""

    root: Path
    repository: Path | None = None
    bootstrap: bool = False

    def files(self, at: str | None = None) -> dict[str, bytes]:
        base = base_path(self.root)
        if at is not None:
            try:
                reader = RevisionReader.open(at, targets=(self.root, base), start=self.repository)
            except (OSError, ValueError, GitError) as error:
                message = f"{base.parent} has no old state {at}: {error}"
                raise ValueError(message) from error
            return RevisionSource(reader, self.root, at).files()
        paths = working_paths(self.root, self.repository, bootstrap=self.bootstrap)
        if inspect_path(base) is not None:
            paths.add(base)
        for path in sorted(paths):
            require_contained(path, self.repository)
        # What is loaded keeps the order of these files (answers among them), and a set of paths has a new order in each process.
        return {path.relative_to(base.parent).as_posix(): read_document(path) for path in sorted(paths)}


@dataclass(frozen=True)
class RevisionSource:
    """The same files as `reader`'s commit holds them, under the names they would have in the folder."""

    reader: RevisionReader
    root: Path
    revision: str

    def files(self) -> dict[str, bytes]:
        reader, root, base = self.reader, self.root, base_path(self.root)
        repo = reader.root
        tree = reader.tree()
        relative = root.relative_to(repo)
        reader.require_directory(tree, relative)
        present = {parent.as_posix() for name in tree.files for parent in (Path(name), *Path(name).parents)}
        refuse_legacy(root, lambda path: path.relative_to(repo).as_posix() in present)
        prefix = "" if relative == Path() else relative.as_posix() + "/"
        base_name = base.relative_to(repo).as_posix()
        paths = [path for path in tree.files if path.startswith(prefix) and path.endswith(YAML.suffix)]
        for path in tree.files:
            if not path.startswith(prefix):
                continue
            for parent in Path(path).parents:
                if parent.as_posix().startswith(prefix) and ledger_path(parent.relative_to(relative)):
                    message = f"snapshot ledger {parent} is a directory at requested revision {self.revision} (commit {reader.commit})"
                    raise ValueError(message)
        if not paths:
            message = f"entry directory unavailable at revision: {self.revision}"
            raise ValueError(message)
        if base_name in tree.files:
            paths.append(base_name)
        files: dict[str, bytes] = {}
        for path, content in tree.read_many(paths).items():
            if content is None:
                message = f"snapshot file unavailable: {path}"
                raise ValueError(message)
            files[base.name if path == base_name else (Path(root.name) / Path(path).relative_to(relative)).as_posix()] = content
        return files


def working_paths(root: Path, repository: Path | None, *, bootstrap: bool = False) -> set[Path]:
    paths = set()
    try:
        require_contained(root, repository)
        refuse_legacy(root, lambda path: inspect_path(path, follow_symlinks=False) is not None)
        if not classify_root(root, bootstrap=bootstrap):
            return paths
    except OSError as error:
        discovery_error(error)
    pending = [root]
    while pending:
        directory = pending.pop()
        try:
            require_contained(directory, repository)
            with os.scandir(directory) as entries:
                for entry in entries:
                    path = directory / entry.name
                    if discovered_directory(path, root):
                        pending.append(path)
                    # Include YAML directories for the reader to refuse; follow no directory links.
                    if entry.name.endswith(YAML.suffix):
                        paths.add(path)
        except OSError as error:
            discovery_error(error)
    return paths


def discovered_directory(path: Path, root: Path) -> bool:
    inspected = inspect_path(path, follow_symlinks=False)
    if inspected is None:
        message = f"snapshot path disappeared during discovery: {path}"
        raise ValueError(message)
    if path.is_relative_to(root / HISTORY_DIRECTORY) and stat.S_ISLNK(inspected.st_mode):
        message = f"history path must not be a symlink: {path}"
        raise ValueError(message)
    return stat.S_ISDIR(inspected.st_mode)


def require_contained(path: Path, repository: Path | None) -> None:
    if repository is not None and not path.resolve().is_relative_to(repository):
        message = f"snapshot target outside repository: {path}"
        raise ValueError(message)


def ledger_path(relative: Path) -> bool:
    """Recognize legacy evidence without stealing a normal kind/removed.yml entry."""
    return relative.name == "removed.yml" and not (len(relative.parts) == 2 and relative.parts[0] in KINDS)
