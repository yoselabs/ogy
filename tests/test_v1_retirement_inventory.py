"""The retirement document must name every remaining v1 surface (ogy-51ln)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from ogy.commandnames import COMMANDS
from ogy.model import Problem
from ogy.receipts import Status

ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = ROOT / "docs/thoughts/v1-retirement.md"


def missing_names(text: str, names: set[str], group: str = "modules") -> list[str]:
    """Read complete comma-separated names from the designated inventory table."""
    heading = {
        "commands": r"## 1\. Commands\b",
        "kinds": r"## 2\. Kinds\b",
        "Problem values": r"## 3\. Checks\b",
        "Status values": r"### Work labels\b",
        "modules": r"## 9\. Every top-level v1 module\b",
    }[group]
    section = re.search(rf"^{heading}[^\n]*\n(.*?)(?=^#{{1,6}} |\Z)", text, re.MULTILINE | re.DOTALL)
    found: set[str] = set()
    for line in section[1].splitlines() if section else []:
        if not line.startswith("|"):
            continue
        column = line.split("|", 2)[1].strip()
        if group == "modules" and ":" in column:
            column = column.split(":", 1)[1]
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
    assert missing_names("## 9. Every top-level v1 module\n" + text, {"cli.py"}) == ["cli.py"]


@pytest.mark.parametrize("text", ["| cli.py, model.py | job |", "| `cli.py` | job |"])
def test_literal_names_count(text: str) -> None:
    assert missing_names("## 9. Every top-level v1 module\n" + text, {"cli.py"}) == []


@pytest.mark.parametrize(
    ("group", "names", "text"),
    [
        ("commands", set(COMMANDS), "## 1. Commands\n\n## 2. Kinds\n" + ", ".join(f"`{name}`" for name in COMMANDS)),
        ("commands", {"read"}, "## 1. Commands\n| read back | job |\n"),
        ("Status values", {"uncited"}, "### Work labels\n| receipt of an uncited place | job |\n"),
        ("Status values", {"unused"}, "### Work labels\n| unused term | job |\n"),
        ("kinds", {"actor"}, "## 1. Commands\n| actor | job |\n## 2. Kinds\n| other | actor |\n"),
        ("Problem values", {"trial-answer"}, "## 3. Checks\n### Work labels\n| trial-answer | job |\n"),
        (
            "modules",
            {"trial.py"},
            "## 3. Checks\n| trial-answer | `trial.py` |\n## 9. Every top-level v1 module\n| Writes: `trial*.py` | `trial.py` |\n",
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
    assert missing_names(heading + "\n| " + ", ".join(f"`{name}`" for name in names) + " | job |\n", names, group) == []
