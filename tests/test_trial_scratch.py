"""A trial and a dry run never write into the worktree (bead ogy-z0i4): a run killed at any point leaves the tree as it was, and
`ogy check` reports a trial answer that reached the knowledge base."""

import json
import os
lazy from pathlib import Path

import any_yaml
import pytest
from git_porcelain import dirty_rels, git_dir
from tests.test_writes import OPTIONS, tree, w
from tests.v1_fixtures import REASON

from ogy import cli, trial, writes
from ogy.model import Problem
from ogy.target import worktree_findings

FEE = "product/app/decision/fee-amount"
SAID = ("--where", "ai:claude/1", "--at", "2026-11-12T10:05:00+01:00", "--decided", "The fee is set as answered")


def _record() -> str:
    return json.dumps(
        {
            "address": FEE,
            "because": [REASON],
            "question": "How much is the fee?",
            "options": any_yaml.load(OPTIONS),
            "proposal": {"chose": "two", "why": "a guess"},
        }
    )


class Killed(BaseException):
    """What a kill leaves the process: no handler of the run is asked; the test reads the tree where it happened."""


def _watch(monkeypatch: pytest.MonkeyPatch, repo: Path, module: object, seen: list[dict[str, str]], *, die: bool) -> None:
    """Every read of the findings records the worktree's files; with `die` the run is killed at the second one."""

    def spy(target: object) -> list[object]:
        seen.append(tree(repo))
        if die and len(seen) == 2:
            raise Killed
        return worktree_findings(target)  # type: ignore[arg-type]

    monkeypatch.setattr(module, "worktree_findings", spy)


def _untouched(repo: Path) -> bool:
    """Nothing changed or added in the worktree (the committed files are the repository's first commit)."""
    return not dirty_rels(repo, ambient=os.environ)


def test_a_dry_run_never_writes_the_worktree(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    before, seen = tree(repo), []
    _watch(monkeypatch, repo, writes, seen, die=False)
    code, lines = w(repo, "put", "--dry-run", _record())
    assert code == cli.OK, lines
    assert seen and all(files == before for files in seen)  # at every check of the write, the worktree is as it was
    assert tree(repo) == before and _untouched(repo)


def test_a_dry_run_killed_mid_way_leaves_the_tree_unchanged(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    before = tree(repo)
    _watch(monkeypatch, repo, writes, [], die=True)
    with pytest.raises(Killed):
        w(repo, "put", "--dry-run", _record())
    assert tree(repo) == before and _untouched(repo)
    git = git_dir(repo)
    assert git is not None and not list(git.glob("ogy-scratch-*"))  # a clean unwind takes its scratch copy with it


def test_the_trial_of_each_option_never_puts_its_answer_in_the_worktree(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[dict[str, str]] = []
    _watch(monkeypatch, repo, trial, seen, die=False)
    code, lines = w(repo, "put", _record())
    assert code == cli.OK, lines
    assert len(seen) >= 2  # the baseline and the option not in force
    assert not any("ai:ogy/trial" in text for files in seen for text in files.values())  # the real files hold no trial answer
    assert not any("ai:ogy/trial" in text or "9999-12-31" in text for text in tree(repo).values())


def test_a_trial_killed_mid_way_leaves_no_trial_answer(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _watch(monkeypatch, repo, trial, [], die=True)
    with pytest.raises(Killed):
        w(repo, "put", _record())
    assert not any("trial" in text for text in tree(repo).values())
    assert _untouched(repo)  # the put itself was undone, as a refused one is


def test_check_reports_an_answer_that_a_trial_left(repo: Path) -> None:
    assert w(repo, "put", _record())[0] == cli.OK
    assert w(repo, "answer", FEE, "one", "--said", "One euro", *SAID)[0] == cli.OK
    assert w(repo, "check") == (cli.OK, ["ok"])
    path = repo / "docs/kb/product/app/decision/fee-amount.yml"
    path.write_text(path.read_text().replace("One euro", "trial"))
    code, lines = w(repo, "check")
    assert code == cli.FINDINGS and any(str(Problem.TRIAL_ANSWER) in line for line in lines), lines
    path.write_text(path.read_text().replace("trial", "One euro").replace("2026-11-12T10:05:00+01:00", "9999-12-31T23:59:59+00:00"))
    assert any(str(Problem.TRIAL_ANSWER) in line for line in w(repo, "check")[1])
