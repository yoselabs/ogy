"""The retirement document must name every remaining v1 surface (ogy-51ln)."""

from __future__ import annotations

import re
from pathlib import Path
lazy from collections.abc import Iterator

import pytest

from ogy.commandnames import COMMANDS
from ogy.model import Problem
from ogy.receipts import Status

ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = ROOT / "docs/thoughts/v1-retirement.md"
TABLE_HEADER = "| Names | Destination |\n|---|---|\n"


def unfenced_text(text: str) -> str:
    lines = []
    fence = ""
    for line in text.splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = ""
        elif marker:
            fence = marker[1]
        else:
            lines.append(line)
        if marker or fence:
            lines.append("")
    return "\n".join(lines)


def table_first_columns(text: str) -> Iterator[str]:
    previous: list[str] = []
    width = 0
    for line in text.splitlines():
        cells = (
            [cell.strip() for cell in line.strip().split("|")[1:-1]] if line.strip().startswith("|") and line.strip().endswith("|") else []
        )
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
        "commands": r"## 1\. Commands\b",
        "kinds": r"## 2\. Kinds\b",
        "Problem values": r"## 3\. Checks\b",
        "Status values": r"### Work labels\b",
        "modules": r"## 9\. Every top-level v1 module\b",
    }[group]
    section = re.search(rf"^{heading}[^\n]*\n(.*?)(?=^#{{1,6}} |\Z)", unfenced_text(text), re.MULTILINE | re.DOTALL)
    found: set[str] = set()
    for first_column in table_first_columns(section[1]) if section else []:
        column = first_column.split(":", 1)[1] if group == "modules" and ":" in first_column else first_column
        found.update(name.strip().removeprefix("`").removesuffix("`") for name in column.split(","))
    return sorted(names - found)


@pytest.mark.parametrize(
    ("group", "names"),
    [
        ("commands", set(COMMANDS)),
        ("Problem values", {item.value for item in Problem}),
        ("Status values", {item.value for item in Status}),
        ("kinds", {path.stem for path in (ROOT / "src/ogy/ontologies/software/kinds").glob("*.yml")}),
        ("modules", {path.name for path in (ROOT / "src/ogy").glob("*.py")}),
    ],
)
def test_inventory_names_every_v1_surface(group: str, names: set[str]) -> None:
    missing = missing_names(DOCUMENT.read_text(encoding="utf-8"), names, group)
    assert not missing, f"Retirement inventory missing {group}: {', '.join(missing)}"


@pytest.mark.parametrize("text", ["prose cli.py", "`old-cli.py`", "| other | cli.py |", "`kind*.py`", "| cli.py-extra | job |"])
def test_substrings_prose_and_destination_columns_do_not_count(text: str) -> None:
    assert missing_names("## 9. Every top-level v1 module\n" + TABLE_HEADER + text, {"cli.py"}) == ["cli.py"]


@pytest.mark.parametrize("text", ["| cli.py, model.py | job |", "| `cli.py` | job |"])
def test_literal_names_count(text: str) -> None:
    assert missing_names("## 9. Every top-level v1 module\n" + TABLE_HEADER + text, {"cli.py"}) == []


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
def test_moving_module_row_into_fenced_example_exposes_omission(fence: str) -> None:
    text = DOCUMENT.read_text(encoding="utf-8")
    row = next(line for line in text.splitlines() if line.startswith("| `brief.py`, `briefchange.py` |"))
    text = text.replace(row, f"{fence}\n{row}\n{fence[:3]}")
    assert missing_names(text, {"brief.py", "briefchange.py"}) == ["brief.py", "briefchange.py"]
