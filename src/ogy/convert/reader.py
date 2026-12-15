"""Raw v1 YAML read by file position alone. The layout is written out here; no v1 module is imported."""

from __future__ import annotations

import os
from dataclasses import dataclass
lazy from pathlib import Path

import any_yaml

from ogy.convert.track import Census, tracked
lazy from ogy.v3.values import Value

LIST_FILES = {
    "actors.yml": "actor",
    "goals.yml": "goal",
    "pains.yml": "pain",
    "capabilities.yml": "capability",
    "quantities.yml": "quantity",
    "enums.yml": "enum",
    "settings.yml": "setting",
    "glossary.yml": "term",
    "principles.yml": "principle",
}
FILE_KINDS = frozenset({"decision", "rule", "workflow", "entity", "interface", "handler", "dependency"})
BUILT = "built"
REMOVED = "removed.yml"
AREA = "area.yml"


@dataclass(frozen=True)
class V1Entry:
    address: str
    layer: str
    area: str
    kind: str
    ident: str
    data: dict[str, Value]

    @property
    def census(self) -> Census:
        return self.data.census  # type: ignore[attr-defined, no-any-return]


@dataclass(frozen=True)
class V1Read:
    entries: list[V1Entry]
    removed: list[tuple[str, dict[str, Value]]]
    built_files: int
    built_lines: int
    unread: list[tuple[str, str]]


def home_of(parts: tuple[str, ...]) -> tuple[str, str, tuple[str, ...]] | None:
    """Layer, area and the rest of a path below the knowledge base, or None when no entry file can sit there."""
    if parts[0] == "constitution" and len(parts) == 2:
        return "", "constitution", parts[1:]
    if parts[0] in {"product", "software"} and len(parts) >= 3:
        return parts[0], parts[1], parts[2:]
    return None


def entries_of(layer: str, area: str, tail: tuple[str, ...], data: object, *, rel: str, unread: list[tuple[str, str]]) -> list[V1Entry]:
    prefix = f"{layer}/{area}" if layer else area
    if tail == (AREA,) and isinstance(data, dict):
        return [V1Entry(f"{prefix}/area/{area}", layer, area, "area", area, tracked(data, Census()))]
    if len(tail) == 1 and tail[0] in LIST_FILES and isinstance(data, list):
        kind = LIST_FILES[tail[0]]
        items = [item for item in data if isinstance(item, dict) and isinstance(item.get("id"), str)]
        if len(items) != len(data):
            unread.append((rel, "a list item without an id"))
        return [V1Entry(f"{prefix}/{kind}/{item['id']}", layer, area, kind, str(item["id"]), tracked(item, Census())) for item in items]
    if len(tail) == 2 and tail[0] in FILE_KINDS and isinstance(data, dict):
        ident = tail[1].removesuffix(".yml")
        return [V1Entry(f"{prefix}/{tail[0]}/{ident}", layer, area, tail[0], ident, tracked(data, Census()))]
    unread.append((rel, "no v1 entry file sits at this path"))
    return []


def yaml_files(root: Path, unread: list[tuple[str, str]]) -> list[Path]:
    """Every .yml file under the root, sorted. A directory that cannot be listed, or an entry whose type cannot be told, is named as
    unread; a root that cannot be listed, or that does not exist, refuses the run (an unreadable base is not an empty one)."""
    if not root.is_dir():
        message = f"{root} is not a directory"
        raise NotADirectoryError(message)
    found: list[Path] = []
    pending = [root]
    while pending:
        folder = pending.pop()
        try:
            with os.scandir(folder) as listing:
                children = list(listing)
        except OSError as error:
            if folder == root:
                raise
            unread.append((folder.relative_to(root).as_posix(), f"directory could not be read: {error.strerror}"))
            continue
        for child in children:
            path = Path(child.path)
            try:
                if child.is_symlink():  # v1's worktree source skips links, so v1's check never read this one
                    unread.append((path.relative_to(root).as_posix(), "a symbolic link: v1 does not read it"))
                elif child.is_dir():
                    pending.append(path)
                elif child.name.endswith(".yml"):
                    found.append(path)
            except OSError as error:
                unread.append((path.relative_to(root).as_posix(), f"could not be classified: {error.strerror}"))
    return sorted(found)


def read_v1(root: Path) -> V1Read:
    entries: list[V1Entry] = []
    removed: list[tuple[str, dict[str, Value]]] = []
    unread: list[tuple[str, str]] = []
    built_files = built_lines = 0
    for path in yaml_files(root, unread):
        parts = path.relative_to(root).parts
        rel = "/".join(parts)
        if parts[0] == BUILT:
            built_files += 1
            built_lines += len(path.read_text().splitlines())
            continue
        home = home_of(parts)
        if home is None:
            unread.append((rel, "outside <layer>/<area>"))
            continue
        layer, area, tail = home
        try:
            data = any_yaml.load(path.read_text())
        except (ValueError, any_yaml.YAMLError) as error:
            unread.append((rel, f"unreadable YAML: {error}"))
            continue
        if tail == (REMOVED,):
            items = data.get("items") if isinstance(data, dict) else None
            if not isinstance(data, dict) or set(data) != {"format", "items"} or data["format"] != 1 or not isinstance(items, list):
                unread.append((rel, "a removed ledger that is not format 1 with an item list"))
                continue
            for position, item in enumerate(items):
                if isinstance(item, dict):
                    removed.append((f"{layer}/{area}" if layer else area, tracked(item, Census())))
                else:
                    unread.append((f"{rel}#items/{position}", "a removed item that is no mapping"))
            continue
        entries.extend(entries_of(layer, area, tail, data, rel=rel, unread=unread))
    return V1Read(entries, removed, built_files, built_lines, unread)
