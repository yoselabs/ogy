"""The deletion rows of docs/thoughts/v1-retirement.md are a valid leaves-first order of the v1 import graph.

The table is the work still to do: a deletion PR removes its row, so the guard compares the rows with the v1 modules that still exist.
"""

from __future__ import annotations

import ast
import re
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING

from tools.v1_importers import imported_names, markdown_heading, python_paths, table_cells, unfenced_text

if TYPE_CHECKING:
    from collections.abc import Iterable

ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = ROOT / "docs/thoughts/v1-retirement.md"
HEADING = "Deletion waves (computed from the imports)"
ROW_IDS = ["0", "A", "B", "C", "D", "E", "F", "G"]
NAME = re.compile(r"[A-Za-z_][\w]*(?:\.[A-Za-z_][\w]*)*")


def module_name(path: Path) -> str:
    base = ROOT / "src" if path.is_relative_to(ROOT / "src") else ROOT
    parts = list(path.relative_to(base).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def imports_of(path: Path) -> set[str]:
    base = ROOT / "src" if path.is_relative_to(ROOT / "src") else ROOT
    package = path.relative_to(base).with_suffix("").parts[:-1]
    return imported_names(ast.parse(path.read_text(encoding="utf-8")), package)


def with_ancestors(names: Iterable[str], known: set[str]) -> set[str]:
    """Importing `ogy.web.cache` also runs the package `ogy.web`: a module depends on every enclosing package of what it imports."""
    reached = set()
    for name in names:
        parts = name.split(".")
        reached.update(".".join(parts[:size]) for size in range(1, len(parts) + 1))
    return reached & known


@cache
def v1_modules() -> dict[str, Path]:
    """Every Python module of `ogy` outside `ogy.v3` (the package root only names the package)."""
    modules = {module_name(path): path for path in python_paths(ROOT / "src/ogy")}
    return {name: path for name, path in modules.items() if name != "ogy" and not name.startswith("ogy.v3")}


@cache
def imported_by() -> dict[str, set[str]]:
    """For each v1 module, the v1 modules that import it (or one of its packages' submodules)."""
    known = set(v1_modules())
    result: dict[str, set[str]] = {name: set() for name in known}
    for name, path in v1_modules().items():
        for target in with_ancestors({*imports_of(path), name}, known) - {name}:
            result[target].add(name)
    return result


@cache
def waves_table() -> list[tuple[str, list[str], list[str]]]:
    """Each row of the document's table, in order: its id, its modules and the files that go with them."""
    lines = unfenced_text(DOCUMENT.read_text(encoding="utf-8")).splitlines()
    start = next(i for i, line in enumerate(lines) if markdown_heading(line) == (2, HEADING))
    rows = []
    for line in lines[start + 1 :]:
        if markdown_heading(line):
            break
        cells = table_cells(line)
        if len(cells) == 4 and cells[0] not in {"Row", ""} and not set(cells[0]) <= {"-", ":"}:
            modules = [f"ogy.{name.strip()}" for name in cells[1].split(",")]
            files = [] if cells[2] == "none" else [name.strip() for name in cells[2].split(",")]
            rows.append((cells[0], modules, files))
    return rows


def row_of() -> dict[str, int]:
    return {module: index for index, (_, modules, _) in enumerate(waves_table()) for module in modules}


def first_rows(rows: dict[str, int]) -> dict[str, int]:
    """For each file in tests/ and tools/, the earliest row of any v1 module it needs, directly or through another file there."""
    known = set(v1_modules())
    local = {module_name(path): path for directory in ("tests", "tools") for path in python_paths(ROOT / directory)}
    needs: dict[str, set[str]] = {}
    for name, path in local.items():
        reached = imports_of(path)
        needs[name] = {*(reached & known), *(with_ancestors(reached, set(local)) - {name})}
    cache_rows: dict[str, int | None] = {}

    def earliest(name: str, seen: frozenset[str] = frozenset()) -> int | None:
        if name in cache_rows:
            return cache_rows[name]
        found = [rows[item] for item in needs[name] if item in rows]
        found += [row for item in needs[name] - seen - {name} if item in local and (row := earliest(item, seen | {name})) is not None]
        cache_rows[name] = min(found) if found else None
        return cache_rows[name]

    return {str(local[name].relative_to(ROOT)): row for name in local if (row := earliest(name)) is not None}


def test_the_rows_are_in_order_and_name_modules():
    """Given the table, then its ids run in the order 0, A to G (a deleted row is gone) and no cell is empty or malformed."""
    ids = [row for row, _, _ in waves_table()]
    assert ids == [row for row in ROW_IDS if row in ids] and ids
    for _, modules, files in waves_table():
        assert modules, "a row without modules"
        assert all(NAME.fullmatch(name.removeprefix("ogy.")) for name in modules), modules
        assert all(name.endswith(".py") for name in files), files


def test_every_v1_module_is_in_exactly_one_row():
    """Given the v1 modules under src/ogy, then the rows name each once, no module twice and nothing that is gone."""
    listed = [module for _, modules, _ in waves_table() for module in modules]
    assert sorted(set(listed)) == sorted(listed), "a module is listed twice"
    assert set(listed) == set(v1_modules())


def test_no_module_is_imported_from_a_later_row():
    """Given the import graph, then a row deletes only modules whose importers are in the same or an earlier row."""
    rows = row_of()
    late = sorted(
        f"{importer} (row {waves_table()[rows[importer]][0]}) imports {target} (row {waves_table()[rows[target]][0]})"
        for target, importers in imported_by().items()
        for importer in importers
        if rows[importer] > rows[target]
    )
    assert not late, "\n".join(late)


def test_v3_imports_no_v1_module():
    """Given the two packages, then deleting v1 breaks nothing in v3."""
    known = set(v1_modules())
    reached = sorted(
        f"{path.relative_to(ROOT)} imports {name}"
        for path in python_paths(ROOT / "src/ogy/v3")
        for name in with_ancestors(imports_of(path), known)
    )
    assert not reached, "\n".join(reached)


def test_each_test_and_tool_is_in_the_row_of_the_earliest_module_it_needs():
    """Given every file in tests/ and tools/, then it is listed once, in the row where the first v1 module it needs goes."""
    files = [name for _, _, names in waves_table() for name in names]
    assert sorted(set(files)) == sorted(files), "a file is listed twice"
    listed = {name: index for index, (_, _, names) in enumerate(waves_table()) for name in names}
    assert listed == first_rows(row_of())
