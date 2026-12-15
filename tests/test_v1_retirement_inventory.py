"""The retirement document must name every remaining v1 surface (ogy-51ln)."""

from __future__ import annotations

import os
import re
from pathlib import Path
lazy from collections.abc import Iterator

import pytest
from tools.v1_importers import markdown_heading

from ogy.commandnames import COMMANDS
from ogy.model import Problem
from ogy.receipts import Status

ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = ROOT / "docs/thoughts/v1-retirement.md"
TABLE_HEADER = "| Names | Destination |\n|---|---|\n"


def inventory_names(group: str, root: Path = ROOT) -> set[str]:
    names = {
        "commands": lambda: set(COMMANDS),
        "Problem values": lambda: {item.value for item in Problem},
        "Status values": lambda: {item.value for item in Status},
        "kinds": lambda: discovered_names(root / "src/ogy/ontologies/software/kinds", ".yml", stems=True),
        "modules": lambda: discovered_names(root / "src/ogy", ".py"),
    }[group]()
    assert names, f"{group} inventory is empty"
    return names


def discovered_names(folder: Path, suffix: str, *, stems: bool = False) -> set[str]:
    with os.scandir(folder) as entries:
        return {Path(entry.name).stem if stems else entry.name for entry in entries if entry.is_file() and entry.name.endswith(suffix)}


def unfenced_text(text: str) -> str:
    text = re.sub(r"<!--.*?(?:-->|\Z)", "\n", text, flags=re.DOTALL)
    lines = []
    fence = ""
    for line in text.splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = ""
        elif marker:
            fence = marker[1]
        elif not line.startswith(("    ", "\t")):
            lines.append(line)
        else:
            lines.append("")
        if marker or fence:
            lines.append("")
    return "\n".join(lines)


def table_cells(line: str) -> list[str]:
    """Split a complete table row at unescaped pipes, preserving escape pairs."""
    if not line.startswith("|") or not line.rstrip().endswith("|"):
        return []
    cells: list[str] = []
    cell = ""
    escaped = False
    for char in line.rstrip()[1:]:
        if char == "|" and not escaped:
            cells.append(cell.strip())
            cell = ""
        else:
            cell += char
        escaped = char == "\\" and not escaped
    return cells if not cell else []


def table_first_columns(text: str) -> Iterator[str]:
    previous: list[str] = []
    width = 0
    for line in text.splitlines():
        cells = table_cells(line)
        if cells and len(cells) == len(previous) and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            width = len(cells)
        elif width and len(cells) == width:
            yield cells[0]
        else:
            width = 0
        previous = cells


def missing_names(text: str, names: set[str], group: str = "modules") -> list[str]:
    """Read complete comma-separated names from the designated inventory table."""
    heading = {
        "commands": (2, "1. Commands"),
        "kinds": (2, "2. Kinds"),
        "Problem values": (2, "3. Checks"),
        "Status values": (3, "Work labels"),
        "modules": (2, "9. Every top-level v1 module"),
    }[group]
    section: list[str] = []
    selected = False
    for line in unfenced_text(text).splitlines():
        parsed = markdown_heading(line)
        if parsed:
            if selected:
                break
            selected = parsed[0] == heading[0] and (parsed[1] == heading[1] or parsed[1].startswith(heading[1] + " "))
        elif selected:
            section.append(line)
    found: set[str] = set()
    for first_column in table_first_columns("\n".join(section)):
        column = first_column.split(":", 1)[1] if group == "modules" and ":" in first_column else first_column
        found.update(name.strip().removeprefix("`").removesuffix("`") for name in column.split(","))
    return sorted(names - found)


@pytest.mark.parametrize("group", ["commands", "Problem values", "Status values", "kinds", "modules"])
def test_inventory_names_every_v1_surface(group: str) -> None:
    names = inventory_names(group)
    missing = missing_names(DOCUMENT.read_text(encoding="utf-8"), names, group)
    assert not missing, f"Retirement inventory missing {group}: {', '.join(missing)}"


@pytest.mark.parametrize("text", ["prose cli.py", "`old-cli.py`", "| other | cli.py |", "`kind*.py`", "| cli.py-extra | job |"])
def test_substrings_prose_and_destination_columns_do_not_count(text: str) -> None:
    assert missing_names("## 9. Every top-level v1 module\n" + TABLE_HEADER + text, {"cli.py"}) == ["cli.py"]


@pytest.mark.parametrize("text", ["| cli.py, model.py | job |", "| `cli.py` | job |"])
def test_literal_names_count(text: str) -> None:
    assert missing_names("## 9. Every top-level v1 module\n" + TABLE_HEADER + text, {"cli.py"}) == []


@pytest.mark.parametrize("spaces", [1, 2, 3])
def test_indented_heading_ends_inventory_section(spaces: int) -> None:
    text = "## 9. Every top-level v1 module\n" + " " * spaces + "## Archived entries\n" + TABLE_HEADER + "| `cli.py` | job |\n"
    assert missing_names(text, {"cli.py"}) == ["cli.py"]


@pytest.mark.parametrize(
    ("group", "names", "text"),
    [
        ("commands", set(COMMANDS), "## 1. Commands\n\n## 2. Kinds\n" + ", ".join(f"`{name}`" for name in COMMANDS)),
        ("commands", {"read"}, "## 1. Commands\n" + TABLE_HEADER + "| read back | job |\n"),
        ("Status values", {"uncited"}, "### Work labels\n" + TABLE_HEADER + "| receipt of an uncited place | job |\n"),
        ("Status values", {"unused"}, "### Work labels\n" + TABLE_HEADER + "| unused term | job |\n"),
        ("kinds", {"actor"}, "## 1. Commands\n" + TABLE_HEADER + "| actor | job |\n## 2. Kinds\n" + TABLE_HEADER + "| other | actor |\n"),
        ("Problem values", {"trial-answer"}, "## 3. Checks\n### Work labels\n" + TABLE_HEADER + "| trial-answer | job |\n"),
        (
            "modules",
            {"trial.py"},
            "## 3. Checks\n"
            + TABLE_HEADER
            + "| trial-answer | `trial.py` |\n## 9. Every top-level v1 module\n"
            + TABLE_HEADER
            + "| Writes: `trial*.py` | `trial.py` |\n",
        ),
    ],
)
def test_inventory_omissions_cannot_be_covered_elsewhere(group: str, names: set[str], text: str) -> None:
    assert missing_names(text, names, group) == sorted(names)


@pytest.mark.parametrize(
    ("group", "heading", "names"),
    [
        ("commands", "## 1. Commands", {"read", "read back"}),
        ("kinds", "## 2. Kinds", {"actor", "term"}),
        ("Problem values", "## 3. Checks", {"bad-path", "bad-shape"}),
        ("Status values", "### Work labels", {"uncited", "receipt of an uncited place"}),
        ("modules", "## 9. Every top-level v1 module", {"cli.py", "model.py"}),
    ],
)
def test_each_inventory_section_accepts_complete_comma_separated_names(group: str, heading: str, names: set[str]) -> None:
    assert missing_names(heading + "\n" + TABLE_HEADER + "| " + ", ".join(f"`{name}`" for name in names) + " | job |\n", names, group) == []


@pytest.mark.parametrize(
    "text",
    [
        "```markdown\n" + TABLE_HEADER + "| `cli.py` | job |\n```",
        "~~~markdown\n" + TABLE_HEADER + "| `cli.py` | job |\n~~~",
        TABLE_HEADER + "| `cli.py` |",
        TABLE_HEADER + "| `cli.py` | job | extra |",
        "| `cli.py` | job |",
        TABLE_HEADER + "| other | job |\n\n| `cli.py` | job |",
        TABLE_HEADER + "| other | job |\n```\n| `cli.py` | job |\n```",
    ],
)
def test_only_complete_rows_inside_unfenced_tables_count(text: str) -> None:
    assert missing_names("## 9. Every top-level v1 module\n" + text, {"cli.py"}) == ["cli.py"]


@pytest.mark.parametrize("fence", ["```markdown", "~~~markdown"])
@pytest.mark.parametrize("prefix", ["", "Briefs: "])
def test_moving_module_row_into_fenced_example_exposes_omission(fence: str, prefix: str) -> None:
    row = f"| {prefix}`brief.py`, `briefchange.py` | job |"
    text = "## 9. Every top-level v1 module\n" + TABLE_HEADER + row + "\n"
    assert missing_names(text, {"brief.py", "briefchange.py"}) == []
    text = text.replace(row, f"{fence}\n{row}\n{fence[:3]}")
    assert missing_names(text, {"brief.py", "briefchange.py"}) == ["brief.py", "briefchange.py"]


@pytest.mark.parametrize("pipes", [r"\|", r"\\\|"])
def test_escaped_pipes_do_not_split_table_cells(pipes: str) -> None:
    text = "## 9. Every top-level v1 module\n" + TABLE_HEADER + f"| Briefs: `brief.py` | keep {pipes} explain |\n"
    assert missing_names(text, {"brief.py"}) == []


@pytest.mark.parametrize("pipes", ["|", r"\\|", r"\\\\|"])
def test_unescaped_pipes_still_split_table_cells(pipes: str) -> None:
    text = "## 9. Every top-level v1 module\n" + TABLE_HEADER + f"| `brief.py` | job {pipes} extra |\n"
    assert missing_names(text, {"brief.py"}) == ["brief.py"]


@pytest.mark.parametrize("heading", ["##  1. Commands", "##\t1.\tCommands", "  ## 1.   Commands"])
def test_heading_internal_whitespace_is_normalised(heading: str) -> None:
    assert missing_names(heading + "\n" + TABLE_HEADER + "| read | job |\n", {"read"}, "commands") == []


@pytest.mark.parametrize(
    "wrapper", ["comment", "unclosed-comment", "spaces", "tab", "indented-row", "indented-header", "indented-separator"]
)
def test_hidden_or_indented_tables_cannot_supply_inventory(wrapper: str) -> None:
    table = TABLE_HEADER + "| `cli.py` | job |\n"
    if wrapper == "comment":
        table = "<!--\n" + table + "-->"
    elif wrapper == "unclosed-comment":
        table = "<!--\n" + table
    elif wrapper in {"spaces", "tab"}:
        table = "\n".join(("    " if wrapper == "spaces" else "\t") + line for line in table.splitlines())
    else:
        index = {"indented-header": 0, "indented-separator": 1, "indented-row": 2}[wrapper]
        lines = table.splitlines()
        lines[index] = "    " + lines[index]
        table = "\n".join(lines)
    assert missing_names("## 9. Every top-level v1 module\n" + table, {"cli.py"}) == ["cli.py"]


@pytest.mark.parametrize("group", ["kinds", "modules"])
def test_inventory_discovery_propagates_errors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, group: str) -> None:
    (tmp_path / "src/ogy/ontologies/software/kinds").mkdir(parents=True)

    def denied(path: object) -> None:
        raise PermissionError(13, "unreadable inventory", str(path))

    monkeypatch.setattr(os, "scandir", denied)
    with pytest.raises(PermissionError):
        inventory_names(group, tmp_path)


@pytest.mark.parametrize("group", ["commands", "Problem values", "Status values", "kinds", "modules"])
def test_empty_inventory_is_an_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, group: str) -> None:
    (tmp_path / "src/ogy/ontologies/software/kinds").mkdir(parents=True)
    for name in ("COMMANDS", "Problem", "Status"):
        monkeypatch.setitem(globals(), name, ())
    with pytest.raises(AssertionError, match="empty"):
        inventory_names(group, tmp_path)
