"""A change to the ontology, a skill or the checker names its eval (decision/change-names-its-eval).

The commit-msg hook calls `main`: a commit that stages a guarded path must end its subject with `(evals: <ledger record>)` or
`(evals: untested)`. A named record must exist as `evals/records/ledger/*<record>*.md`; `tests/repo/test_eval_named.py` checks the log."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from git_porcelain import RealRepo

if TYPE_CHECKING:
    from collections.abc import Sequence

ROOT = Path(__file__).resolve().parents[1]
GUARDED_PREFIXES = ("ontologies/", "skills/")
GUARDED_FILES = frozenset({"src/ogy/entries/rules.py", "src/ogy/check/guards.py"})
NAMED = re.compile(r"\(evals: ([^()]+)\)\s*$")
UNTESTED = "untested"


def guarded(paths: Sequence[str]) -> list[str]:
    return [path for path in paths if path.startswith(GUARDED_PREFIXES) or path in GUARDED_FILES]


def named(subject: str) -> str | None:
    """The record (or `untested`) the subject ends with, if any."""
    found = NAMED.search(subject.strip())
    return found.group(1).strip() if found else None


def resolves(named_text: str, root: Path = ROOT) -> bool:
    """`untested` anywhere in a comma list passes; otherwise every listed record must exist."""
    parts = [part.strip() for part in named_text.split(",")]
    return UNTESTED in parts or all(record_exists(part, root) for part in parts)


def record_exists(record: str, root: Path = ROOT) -> bool:
    return bool(record) and any((root / "evals/records/ledger").glob(f"*{record}*.md"))


def refusal(subject: str, paths: Sequence[str], root: Path = ROOT) -> str | None:
    """Why this commit may not land, or None. Merges and commits touching no guarded path pass."""
    touched = guarded(paths)
    if not touched or subject.startswith("Merge "):
        return None
    record = named(subject)
    if record is None:
        return f"{touched[0]} changed: end the subject with (evals: <ledger record>) or (evals: untested)"
    if not resolves(record, root):
        return f"(evals: {record}) names no file evals/records/ledger/*{record}*.md"
    return None


def main(argv: Sequence[str]) -> int:
    """commit-msg hook: `argv[0]` is the message file."""
    subject = Path(argv[0]).read_text(encoding="utf-8").splitlines()[0] if argv else ""
    staged = RealRepo(ROOT, ambient=os.environ).index_from_env(os.environ).changed_paths()
    problem = refusal(subject, staged)
    if problem:
        sys.stderr.write(f"eval-named: {problem}\n")
    return 1 if problem else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
