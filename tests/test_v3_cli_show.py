"""The v3 show verb lives in its own module behind the dispatcher (lane C seam)."""

from pathlib import Path
from shutil import copytree

import pytest

from ogy.v3.cli import run

POND = Path(__file__).parents[1] / "tests/fixtures/v3/pet-shop/entries"


def test_show_missing_address_exits_4(tmp_path, capsys):
    """An address not in the snapshot prints not found and exits 4."""
    assert run(["show", "flow/nothing-here", str(copytree(POND, tmp_path / "shop" / "entries"))]) == 4
    assert "not found: flow/nothing-here" in capsys.readouterr().out


def test_show_refuses_unknown_flag(capsys):
    """Unknown flags fail argument parsing."""
    with pytest.raises(SystemExit) as exited:
        run(["show", "flow/launch", "--nonexistent"])
    assert exited.value.code == 2
