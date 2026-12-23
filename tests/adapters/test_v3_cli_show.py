"""The v3 show verb lives in its own module behind the dispatcher (lane C seam)."""

from pathlib import Path
from shutil import copytree

from ogy.adapters.cli import run

POND = Path(__file__).parents[2] / "tests/fixtures/v3/pet-shop/entries"


def test_show_missing_address_exits_4(tmp_path, capsys):
    """An address not in the snapshot prints not found and exits 4."""
    assert run(["show", "flow/nothing-here", str(copytree(POND, tmp_path / "shop" / "entries"))]) == 4
    assert "not found: flow/nothing-here" in capsys.readouterr().err


def test_show_refuses_unknown_flag(capsys):
    """Unknown flags fail argument parsing."""
    assert run(["show", "flow/launch", "--nonexistent"]) == 2


def test_show_without_a_directory_says_it_was_not_found(tmp_path, capsys, monkeypatch):
    """A directory that holds no entries/ is a wrong place, not a corrupt base: say so and say how to pass it."""
    monkeypatch.chdir(tmp_path)
    assert run(["show", "decision/one-write-path"]) == 3
    err = capsys.readouterr().err
    assert "was not found; pass the knowledge base directory" in err
    assert "corrupt" not in err
