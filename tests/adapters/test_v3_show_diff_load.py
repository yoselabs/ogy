"""ogy-lcul: `show --view diff` and `check --since` read their earlier snapshot through one loader, with these answers."""

from pathlib import Path
from shutil import copytree

import pytest
from tests.conftest import commit, init_repo

from ogy.adapters.cli import run

POND = Path(__file__).parents[1] / "fixtures/v3/pet-shop/entries"


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    init_repo(tmp_path)
    copytree(POND, tmp_path / "shop" / "entries")
    return tmp_path


def diff(repo: Path, against: str) -> int:
    return run(["show", "--view", "diff", "--against", against, str(repo / "shop"), "--repo", str(repo)])


def test_a_revision_that_is_not_there_is_an_unreadable_base_with_exit_3(repo, capsys):
    commit(repo, "first")
    assert diff(repo, "no-such-revision") == 3
    err = capsys.readouterr().err
    assert err.count("# snapshot:") == 1
    assert err.endswith("shop/entries: revision unavailable: no-such-revision\n")


def test_a_tree_revision_is_a_usage_error_with_exit_2(repo, capsys):
    commit(repo, "first")
    assert diff(repo, "HEAD^{tree}") == 2
    assert "revision" in capsys.readouterr().err


def test_an_earlier_base_that_does_not_load_names_each_error_once_under_one_header(repo, capsys):
    (repo / "shop/entries/pain/broken.yml").write_text("not: valid")
    commit(repo, "broken")
    (repo / "shop/entries/pain/broken.yml").unlink()
    assert diff(repo, "HEAD") == 3
    err = capsys.readouterr().err
    assert "pain/broken" in err
    assert "# since:" not in err


def test_check_since_gives_the_same_three_refusals(repo, capsys):
    commit(repo, "first")
    check = ["check", str(repo / "shop"), "--repo", str(repo), "--since"]
    assert run([*check, "no-such-revision"]) == 2
    assert capsys.readouterr().err.startswith("--since no-such-revision: ")
    assert run([*check, "HEAD^{tree}"]) == 2
    assert capsys.readouterr().err.startswith("--since HEAD^{tree}: ")
    (repo / "shop/entries/pain/broken.yml").write_text("not: valid")
    commit(repo, "broken")
    (repo / "shop/entries/pain/broken.yml").unlink()
    assert run([*check, "HEAD"]) == 2
    assert capsys.readouterr().err.startswith("--since HEAD: no readable base at that revision: ")
