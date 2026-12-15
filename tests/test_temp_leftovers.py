"""Private gate temp directories contain only attributed empty lock files."""

from pathlib import Path

import pytest
from tools.temp_leftovers import main


def test_empty_directory_is_clean(tmp_path, capsys):
    assert main([str(tmp_path)]) == 0
    assert capsys.readouterr().out == "clean\n"


def test_empty_uv_lock_is_named(tmp_path, capsys):
    (tmp_path / "uv-94f240b4c28649e2.lock").touch()
    assert main([str(tmp_path)]) == 0
    assert capsys.readouterr().out == "uv-94f240b4c28649e2.lock: left by every `uv run` step (uv's per-project lock, zero bytes)\n"


@pytest.mark.parametrize(
    "name,kind",
    [
        ("uv-94f240b4c28649e2.lock", "nonempty"),
        ("stray", "directory"),
        ("unknown", "file"),
        ("uv-.lock", "file"),
        ("uv-foo.lock", "file"),
        ("uv-94f240b4c28649e2.lock", "symlink"),
        ("uv-94f240b4c28649e2.lock", "directory"),
        ("uv-94F240B4C28649E2.lock", "file"),
        ("uv-94f240b4c28649e.lock", "file"),
        ("uv-94f240b4c28649e20.lock", "file"),
    ],
)
def test_unknown_leftovers_fail(tmp_path, capsys, name, kind):
    entry = tmp_path / name
    if kind == "directory":
        entry.mkdir()
    elif kind == "symlink":
        target = tmp_path.parent / f"{tmp_path.name}-target"
        target.touch()
        entry.symlink_to(target)
    else:
        entry.write_text("contents" if kind == "nonempty" else "")
    assert main([str(tmp_path)]) == 1
    assert capsys.readouterr().out == f"{name}: left by an unknown step\n"


@pytest.mark.parametrize("kind", ["missing", "file"])
def test_invalid_directory_exits_two(tmp_path, capsys, kind):
    entry = tmp_path / "invalid"
    if kind == "file":
        entry.touch()
    with pytest.raises(SystemExit) as exited:
        main([str(entry)])
    assert exited.value.code == 2
    assert "not a directory" in capsys.readouterr().err


def test_help_changes_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as exited:
        main(["--help"])
    assert exited.value.code == 0
    assert "DIR" in capsys.readouterr().out
    assert list(Path.cwd().iterdir()) == []


def test_unknown_flag_exits_two(tmp_path, capsys):
    with pytest.raises(SystemExit) as exited:
        main([str(tmp_path), "--unknown"])
    assert exited.value.code == 2
    assert "unrecognized arguments" in capsys.readouterr().err
