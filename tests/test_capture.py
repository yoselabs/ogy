"""Uncaptured code: the repository holds code and no entry of the area a change touches cites any, so `ogy work` lists the
area and the do-now says to capture it before the why wait (decisions product/inspection/decision/baseline-first and
capture-before-why)."""

import json
import os
lazy from pathlib import Path

import pytest
from git_porcelain import run_git
from tests.conftest import AREAS, CODE, commit, ogy

from ogy import cli

WHY = "product/app/decision/why-lend"
GOAL = "product/app/goal/lend"
WHY_DECISION = f"""\
question: Why lend?
options:
  yes: {{label: Members borrow tools, sets: {{{GOAL}: {{says: Members borrow tools.}}}}}}
proposal: {{chose: yes, why: The owner said so.}}
"""
# Two areas: product/app and software/app, which holds only its area entry.
CAPTURE = "do now (agent): capture from code what product/app holds (2 area(s)): 1 code file(s) and no entry of this area cites one"


def _repo(root: Path, files: dict[str, str]) -> Path:
    """A committed repository: ogy.yml declaring Python, the areas, a why waiting on the owner, and `files`."""
    run_git(root, "init", "-q", "-b", "main", ambient=os.environ)
    every = {
        "ogy.yml": "land: main\nevidence: {code: [.py]}\nproof: [.py]\n",
        **{f"docs/kb/{rel}": text for rel, text in AREAS.items()},
        f"docs/kb/{WHY}.yml": WHY_DECISION,
        "docs/kb/product/app/goals.yml": "- {id: lend, says: Members borrow tools.}\n",
        **files,
    }
    for rel, text in every.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    commit(root, "first")
    return root


@pytest.mark.parametrize("rev", [".", "HEAD"])
def test_code_no_entry_cites_is_captured_before_the_why_wait(tmp_path: Path, rev: str) -> None:
    repo = _repo(tmp_path, {"app.py": CODE})
    code, lines = ogy(repo, "--rev", rev, "work")
    assert code == cli.FINDINGS, lines
    assert any(line.startswith("uncaptured: product/app/area/app ") for line in lines), lines
    assert lines[-1].startswith(CAPTURE), lines  # before the why wait, which only rides on the side


def test_once_an_entry_cites_the_code_the_why_wait_comes_back(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path,
        {"app.py": CODE, "docs/kb/product/app/actors.yml": "- {id: member, says: A borrower., nature: human, src: ['code:app.py#lend']}\n"},
    )
    lines = ogy(repo, "--rev", ".", "work")[1]
    assert not any("uncaptured" in line for line in lines), lines
    assert lines[-1].startswith(f"do now (owner): answer {WHY} in ogy review"), lines


def test_a_repository_without_code_has_nothing_to_capture(tmp_path: Path) -> None:
    repo = _repo(tmp_path, {"notes.txt": "no code here\n"})
    lines = ogy(repo, "--rev", ".", "work")[1]
    assert not any("uncaptured" in line or "capture from code" in line for line in lines), lines


def test_an_area_a_change_touches_is_captured_even_when_another_area_is(tmp_path: Path) -> None:
    """The whole list counts the whole knowledge base; a scope or a write counts the areas it touches."""
    cited = "- {id: member, says: A borrower., nature: human, src: ['code:app.py#lend']}\n"
    shop = {"docs/kb/product/shop/area.yml": "says: The shop.\n", "docs/kb/product/shop/pains.yml": "- {id: slow, says: Slow.}\n"}
    repo = _repo(tmp_path, {"app.py": CODE, "docs/kb/product/app/actors.yml": cited, **shop})
    assert not any("uncaptured" in line for line in ogy(repo, "--rev", ".", "work")[1])
    scoped = ogy(repo, "--rev", ".", "work", "product/shop")[1]
    assert any(line.startswith("uncaptured: product/shop/area/shop ") for line in scoped), scoped
    assert scoped[-1].startswith("do now (agent): capture from code what product/shop holds"), scoped
    pain = {"address": "product/shop/pain/lost", "says": "Orders get lost."}
    code, lines = ogy(repo, "--rev", ".", "put", json.dumps([pain]))
    assert code == cli.OK and lines[-1].startswith("do now (agent): capture from code what product/shop holds"), lines
