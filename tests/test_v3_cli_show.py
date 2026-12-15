"""The v3 show verb lives in its own module behind the dispatcher (lane C seam)."""

from pathlib import Path
from shutil import copytree

import pytest

from ogy.v3 import cli, cli_show
from ogy.v3.cli import run

POND = Path(__file__).parents[1] / "tests/fixtures/v3/pet-shop"


def test_show_verb_is_registered_by_its_module(capsys, monkeypatch):
    """The dispatcher builds the show parser from cli_show, not inline."""
    assert cli.MODULES["show"] is cli_show
    assert cli_show.NAME == "show"
    monkeypatch.setenv("NO_COLOR", "1")  # a forced colour would put escapes between the verb and its help
    monkeypatch.setenv("PYTHON_COLORS", "0")
    with pytest.raises(SystemExit) as exited:
        run(["--help"])
    assert exited.value.code == 0
    help_text = capsys.readouterr().out
    assert len(cli_show.HELP.strip()) > 0
    assert f"{cli_show.NAME} {cli_show.HELP}" in " ".join(help_text.split())


def test_show_missing_address_exits_4(tmp_path, capsys):
    """An address not in the snapshot prints not found and exits 4."""
    assert run(["show", "flow/nothing-here", str(copytree(POND, tmp_path / "shop"))]) == 4
    assert "not found: flow/nothing-here" in capsys.readouterr().out


def test_show_refuses_unknown_flag(capsys):
    """Unknown flags fail argument parsing."""
    with pytest.raises(SystemExit) as exited:
        run(["show", "flow/launch", "--nonexistent"])
    assert exited.value.code == 2
