"""decision/one-copy-of-the-base, decision/project-opens-ready and decision/constitution-fits-its-budget: `check` reports the file or
the entry a base lacks, and the constitution's words over their budget."""

import json
from shutil import copytree
from typing import TYPE_CHECKING

from tests.adapters.test_mcp_v3 import PET_SHOP
from tests.conftest import init_repo

from ogy.check import context_budget
from ogy.check.checks import check
from ogy.check.context_budget import constitution_words
from ogy.entries.rules import Rule
from ogy.storage.snapshot import Snapshot, load

if TYPE_CHECKING:
    from pathlib import Path

ENTRY = {"command": "uv", "args": ["run", "--frozen", "--no-sync", "python", "-I", "-m", "ogy", "mcp"]}


def project(tmp_path: Path, entry: object = ENTRY) -> Path:
    (tmp_path / "project").mkdir(parents=True)
    home = init_repo(tmp_path / "project")
    copytree(PET_SHOP, home / "kb")
    (home / ".mcp.json").unlink()
    if entry is not None:
        (home / ".mcp.json").write_text(json.dumps({"mcpServers": {"ogy": entry}}))
    return home


def found(home: Path, variant: Rule) -> list[str]:
    snapshot = load(home / "kb", repository=home)
    return [finding.subject for finding in check(snapshot) if finding.variant == variant]


def test_a_clean_base_with_the_pinned_entry_reports_neither(tmp_path: Path) -> None:
    home = project(tmp_path)
    assert found(home, Rule.STRAY_FILE) == [] and found(home, Rule.MCP_ENTRY) == []


def test_a_stray_file_in_the_base_is_reported_by_name(tmp_path: Path) -> None:
    home = project(tmp_path)
    (home / "kb/entries/.cache.json").write_text("{}")
    (home / "kb/board.yml").write_text("a: b\n")
    assert found(home, Rule.STRAY_FILE) == ["board.yml", "entries/.cache.json"]


def test_a_missing_or_wrong_mcp_entry_is_reported(tmp_path: Path) -> None:
    assert found(project(tmp_path / "a", None), Rule.MCP_ENTRY) == [".mcp.json"]
    assert found(project(tmp_path / "b", {"command": "ogy", "args": ["mcp"]}), Rule.MCP_ENTRY) == [".mcp.json"]
    assert found(project(tmp_path / "c", ["not", "a", "server"]), Rule.MCP_ENTRY) == [".mcp.json"]


def test_a_base_outside_a_repository_has_no_mcp_expectation(tmp_path: Path) -> None:
    base = copytree(PET_SHOP, tmp_path / "loose")
    assert [finding for finding in check(load(base)) if finding.variant == Rule.MCP_ENTRY] == []


def over(snapshot: Snapshot) -> list[str]:
    return [finding.subject for finding in check(snapshot) if finding.variant == Rule.CONSTITUTION_BUDGET]


def test_the_constitution_budget_fires_only_above_the_limit(monkeypatch) -> None:
    snapshot = load(PET_SHOP)
    words = constitution_words(snapshot)
    monkeypatch.setattr(context_budget, "MAX_CONSTITUTION_WORDS", words)
    assert over(snapshot) == []
    monkeypatch.setattr(context_budget, "MAX_CONSTITUTION_WORDS", words - 1)
    assert over(snapshot) == [snapshot.context.constitution]


def test_the_real_limit_blocks_a_constitution_of_341_words_and_passes_326(monkeypatch) -> None:
    snapshot = load(PET_SHOP)
    assert context_budget.MAX_CONSTITUTION_WORDS == 340
    monkeypatch.setattr(context_budget, "constitution_words", lambda _snapshot: 341)
    assert over(snapshot) == [snapshot.context.constitution]
    monkeypatch.setattr(context_budget, "constitution_words", lambda _snapshot: 326)
    assert over(snapshot) == []
