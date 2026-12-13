"""Inspect supplied source locations in immutable Git trees, never in the checkout."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

from any_markdown import find, github_outline
from git_porcelain import GitError

from ogy.v3.links import Finding
from ogy.v3.rules import Rule
from ogy.v3.snapshot import inspection_repo

if TYPE_CHECKING:
    from git_porcelain import Tree

    from ogy.v3.model import Record
    from ogy.v3.snapshot import Snapshot


def check_observations(snapshot: Snapshot) -> list[Finding]:
    findings = []
    for address, entry in snapshot.entries.items():
        for index, source in enumerate(entry.records("src")):
            problem = inspect_source(source)
            if problem:
                field, message = problem
                path = f"src[{index}].{field}"
                findings.append(Finding(Rule.SOURCE_INSPECTION, address, f"{path}: {message}", field_path=path))
    return findings


def inspect_source(source: Record) -> tuple[str, str] | None:
    revision = source.text("revision")
    if not revision or revision == "unknown":
        return "revision", "source has unknown revision; location not inspected"
    if not re.fullmatch(r"[0-9a-f]{7,40}", revision):
        return "revision", "source revision must be an immutable commit id"
    location = source.text("location")
    if not location or location == "unknown":
        return "location", f"source has missing location at {revision}"
    path = location.partition("#")[0]
    if Path(path).is_absolute() or any(part in {"..", ".git"} for part in path.split("/")) or secret_path(path):
        return "location", "source location is not an inspectable repository path"
    return inspect_location(location, revision)


def inspect_location(location: str, revision: str) -> tuple[str, str] | None:
    try:
        cwd = Path.cwd()
        discovery = inspection_repo(cwd)
        root = Path(discovery.run(cwd, "rev-parse", "--show-toplevel", pin=False).out.strip())
        repository = inspection_repo(root)
        commit = str(repository.commit(revision))
        if not commit.startswith(revision):
            return "revision", "source revision must resolve to its immutable commit id"
        tree = repository.tree(commit)
        if tree is None:
            return "revision", f"source has unavailable revision {revision}"
    except GitError, OSError, ValueError:
        return "revision", f"source has unavailable revision {revision}"
    return inspect_blob(tree, location, commit)


def inspect_blob(tree: Tree, location: str, commit: str) -> tuple[str, str] | None:
    path, separator, anchor = location.partition("#")
    try:
        mode = tree.files.get(path)
        if mode is None or mode[0] not in {"100644", "100755"}:
            return "location", f"source has missing location or non-file {location} at {commit}"
        content = tree.read(path)
        if content is None:
            return "location", f"source has missing location {location} at {commit}"
        if separator:
            text = content.decode("utf-8")
            if not anchor or find(text, anchor, rows=github_outline(text)) is None:
                return "location", f"source has missing anchor {location} at {commit}"
    except GitError, OSError, ValueError:
        return "location", f"cannot inspect source location {location} at {commit}"
    return None


def secret_path(path: str) -> bool:
    parts = Path(path).parts
    return any(
        part in {".ssh", ".aws", "tokens", ".tokens", "keychain", "keychains"}
        or (part.startswith(".env") and part not in {".env.example", ".env.sample"})
        for part in parts
    )
