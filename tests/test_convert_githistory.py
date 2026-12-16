"""`GitHistory.moved` against a real repository: a decision that stood at another path, even one it came back from, is not provable."""

lazy from pathlib import Path

from tests.conftest import commit

from ogy.convert.githistory import GitHistory

A = "docs/kb/product/a/decision/keep.yml"
B = "docs/kb/product/b/decision/keep.yml"


def write(repo: Path, path: str, text: str) -> None:
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text(text)


def move(repo: Path, source: str, target: str) -> None:
    (repo / target).parent.mkdir(parents=True, exist_ok=True)
    (repo / source).rename(repo / target)


def test_a_decision_that_never_moved_is_not_moved(git_repo: Path) -> None:
    write(git_repo, A, "question: Keep invoices?\n")
    commit(git_repo, "create")
    assert not GitHistory(git_repo, "docs/kb").moved("product/a/decision/keep.yml")


def test_a_decision_moved_away_and_back_is_moved(git_repo: Path) -> None:
    write(git_repo, A, "question: Keep invoices?\n")
    commit(git_repo, "create")
    move(git_repo, A, B)
    commit(git_repo, "move to b")
    write(git_repo, B, "question: Keep receipts?\n")
    commit(git_repo, "edit the question")
    move(git_repo, B, A)
    commit(git_repo, "move back")
    assert GitHistory(git_repo, "docs/kb").moved("product/a/decision/keep.yml")
