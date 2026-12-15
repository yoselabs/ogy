"""The v3 check verb lives in its own module behind the dispatcher (lane C seam)."""

from pathlib import Path
from shutil import copytree

import pytest

from ogy.v3 import cli, cli_check
from ogy.v3.cli import run

POND = Path(__file__).parents[1] / "tests/fixtures/v3/pet-shop"


def test_check_verb_is_registered_by_its_module(capsys, monkeypatch):
    """The dispatcher builds the check parser from cli_check, not inline."""
    assert cli.MODULES["check"] is cli_check
    assert cli_check.NAME == "check"
    monkeypatch.setenv("NO_COLOR", "1")  # a forced colour would put escapes between the verb and its help
    monkeypatch.setenv("PYTHON_COLORS", "0")
    with pytest.raises(SystemExit) as exited:
        run(["--help"])
    assert exited.value.code == 0
    help_text = capsys.readouterr().out
    assert len(cli_check.HELP.strip()) > 0
    assert f"{cli_check.NAME} {cli_check.HELP}" in " ".join(help_text.split())


def test_check_ready_rejects_empty_selection(tmp_path, capsys):
    """An empty --ready value is refused at parse time with exit 2."""
    with pytest.raises(SystemExit) as exited:
        run(["check", str(copytree(POND, tmp_path / "shop")), "--ready", " "])
    assert exited.value.code == 2
    assert "non-empty" in capsys.readouterr().err


def test_check_help_changes_nothing(capsys):
    """check --help prints usage and exits 0."""
    with pytest.raises(SystemExit) as exited:
        run(["check", "--help"])
    assert exited.value.code == 0
    assert "--ready" in capsys.readouterr().out
