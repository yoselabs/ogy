"""The v3 check verb lives in its own module behind the dispatcher (lane C seam)."""

from pathlib import Path
from shutil import copytree

import pytest

from ogy.v3 import cli, cli_check, cli_put, cli_show
from ogy.v3.cli import run

POND = Path(__file__).parents[1] / "tests/fixtures/v3/pet-shop/entries"


@pytest.mark.parametrize("verb, module", [("check", cli_check), ("put", cli_put), ("show", cli_show)], ids=["check", "put", "show"])
def test_verb_is_registered_by_its_module(capsys, monkeypatch, verb, module):
    """The dispatcher builds each verb's parser from its own module."""
    assert cli.MODULES[verb] is module
    assert verb == module.NAME
    monkeypatch.setenv("NO_COLOR", "1")  # a forced colour would put escapes between the verb and its help
    monkeypatch.setenv("PYTHON_COLORS", "0")
    with pytest.raises(SystemExit) as exited:
        run(["--help"])
    assert exited.value.code == 0
    help_text = capsys.readouterr().out
    assert len(module.HELP.strip()) > 0
    assert f"{module.NAME} {module.HELP}" in " ".join(help_text.split())


def test_check_ready_rejects_empty_selection(tmp_path, capsys):
    """An empty --ready value is refused at parse time with exit 2."""
    with pytest.raises(SystemExit) as exited:
        run(["check", str(copytree(POND, tmp_path / "shop" / "entries")), "--ready", " "])
    assert exited.value.code == 2
    assert "non-empty" in capsys.readouterr().err


def test_check_help_changes_nothing(capsys):
    """check --help prints usage and exits 0."""
    with pytest.raises(SystemExit) as exited:
        run(["check", "--help"])
    assert exited.value.code == 0
    assert "--ready" in capsys.readouterr().out


UNBUILT = "not checked: C1c source inspection (not built)"


def test_ready_discloses_unbuilt_checks_when_the_repository_is_refused(tmp_path, capsys):
    """A --repo that is no repository exits 3, and the unbuilt checks are still named."""
    elsewhere = tmp_path / "plain"
    elsewhere.mkdir()
    assert run(["check", "--repo", str(elsewhere), str(copytree(POND, tmp_path / "shop" / "entries")), "--ready", "flow/launch"]) == 3
    out = capsys.readouterr().out
    assert "repository unavailable" in out
    assert out.count(UNBUILT) == 1


def test_ready_discloses_unbuilt_checks_when_a_load_fails(tmp_path, capsys):
    """An unreadable entry exits 3 as corrupt, and the unbuilt checks are still named."""
    shop = copytree(POND, tmp_path / "shop" / "entries")
    (next((shop / "pain").glob("*.yml"))).write_text("kind: [unclosed\n")
    assert run(["check", str(shop), "--ready", "flow/launch"]) == 3
    out = capsys.readouterr().out
    assert "Integrity corrupt" in out
    assert out.count(UNBUILT) == 1


def test_a_refused_run_without_ready_does_not_claim_unbuilt_checks(tmp_path, capsys):
    shop = copytree(POND, tmp_path / "shop" / "entries")
    (next((shop / "pain").glob("*.yml"))).write_text("kind: [unclosed\n")
    assert run(["check", str(shop)]) == 3
    assert UNBUILT not in capsys.readouterr().out
