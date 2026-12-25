"""A kind named in the agent-facing text exists: `rule` once stood for a kind that is not in `KINDS` (ledger 103)."""

import re
from pathlib import Path

from ogy.entries.schema import KINDS

ROOT = Path(__file__).resolve().parents[2]
NAMED = re.compile(r"`([a-z][a-z-]*)`\s+(?:entry|kind)\b|\bkinds?\s+`([a-z][a-z-]*)`")


def texts():
    skills = (path for path in (ROOT / "skills").rglob("*.md") if "_fixtures" not in path.parts)
    return [ROOT / "AGENTS.md", ROOT / "README.md", *skills, *(ROOT / "docs" / "agents").glob("*.md")]


def named_kinds(path: Path) -> set[str]:
    return {first or second for first, second in NAMED.findall(path.read_text(encoding="utf-8"))}


def test_every_kind_the_docs_name_is_a_kind():
    unknown = {str(path.relative_to(ROOT)): sorted(named_kinds(path) - set(KINDS)) for path in texts() if named_kinds(path) - set(KINDS)}
    assert unknown == {}, f"names a kind that is not in KINDS {KINDS}"


def test_the_pattern_finds_a_kind_that_is_not_one(tmp_path):
    page = tmp_path / "page.md"
    page.write_text("Create a `rule` entry, then a `decision` entry; see kind `pain` and kind `plan`.\n")
    assert named_kinds(page) == {"rule", "decision", "pain", "plan"}
    assert named_kinds(page) - set(KINDS) == {"rule", "plan"}
