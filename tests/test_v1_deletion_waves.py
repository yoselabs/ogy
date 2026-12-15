"""The deletion waves of docs/thoughts/v1-retirement.md match the import graph of the v1 modules."""

from __future__ import annotations

import ast
from functools import cache
from pathlib import Path

from tools.v1_importers import imported_names, markdown_heading, python_paths

ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = ROOT / "docs/thoughts/v1-retirement.md"
HEADING = "Deletion waves (computed from the imports)"


def module_name(path: Path) -> str:
    parts = list(path.relative_to(ROOT / "src").with_suffix("").parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def imports_of(path: Path) -> set[str]:
    relative = path.relative_to(ROOT / "src") if path.is_relative_to(ROOT / "src") else path.relative_to(ROOT)
    package = relative.with_suffix("").parts[:-1]
    return imported_names(ast.parse(path.read_text(encoding="utf-8")), package)


@cache
def v1_modules() -> dict[str, Path]:
    """Every Python module of `ogy` outside `ogy.v3` (the package root only names the package)."""
    modules = {module_name(path): path for path in python_paths(ROOT / "src/ogy")}
    return {name: path for name, path in modules.items() if name != "ogy" and not name.startswith("ogy.v3")}


@cache
def waves_table() -> list[tuple[str, set[str], set[str]]]:
    """Each row of the document's table, in order: its id, its modules and the files that go with them."""
    lines = DOCUMENT.read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if (heading := markdown_heading(line)) and heading == (2, HEADING))
    rows = []
    for line in lines[start + 1 :]:
        if markdown_heading(line):
            break
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) == 5 and cells[0] not in {"Row", "---"}:
            modules = {f"ogy.{name.strip()}" for name in cells[2].split(",")}
            files = set() if cells[3] == "none" else {name.strip() for name in cells[3].split(",")}
            rows.append((cells[0], modules, files))
    return rows


def row_of() -> dict[str, int]:
    return {module: index for index, (_, modules, _) in enumerate(waves_table()) for module in modules}


def test_every_v1_module_is_in_exactly_one_row():
    """Given the v1 modules under src/ogy, then the rows name each once and name nothing else."""
    listed = [module for _, modules, _ in waves_table() for module in modules]
    assert len(listed) == len(set(listed)), "a module is in two rows"
    assert set(listed) == set(v1_modules())


def test_no_module_is_imported_from_a_later_row():
    """Given the import graph, then a row deletes only modules whose importers are in the same or an earlier row."""
    rows = row_of()
    known = set(rows)
    late = sorted(
        f"{importer} (row {waves_table()[rows[importer]][0]}) imports {target} (row {waves_table()[rows[target]][0]})"
        for importer, path in v1_modules().items()
        for target in imports_of(path) & known
        if target != importer and rows[importer] > rows[target]
    )
    assert not late, "\n".join(late)


def test_no_v1_module_imports_v3_and_v3_imports_no_v1_module():
    """Given the two packages, then deleting v1 breaks nothing in v3."""
    known = set(v1_modules())
    reached = sorted(
        f"{path.relative_to(ROOT)} imports {name}" for path in python_paths(ROOT / "src/ogy/v3") for name in imports_of(path) & known
    )
    assert not reached, "\n".join(reached)


def test_each_test_and_tool_is_in_the_row_of_the_earliest_module_it_imports():
    """Given every file in tests/ and tools/, then it is listed in the row where its first imported v1 module goes, and only there."""
    rows, known = row_of(), set(v1_modules())
    first: dict[str, int] = {}
    for directory in ("tests", "tools"):
        for path in python_paths(ROOT / directory):
            reached = [rows[name] for name in imports_of(path) & known]
            if reached:
                first[str(path.relative_to(ROOT))] = min(reached)
    listed = {name: index for index, (_, _, files) in enumerate(waves_table()) for name in files}
    assert listed == first


def test_the_rows_are_numbered_zero_to_g():
    """Given the table, then the row ids run 0, A to G, the order the Order section names."""
    assert [row for row, _, _ in waves_table()] == ["0", "A", "B", "C", "D", "E", "F", "G"]
