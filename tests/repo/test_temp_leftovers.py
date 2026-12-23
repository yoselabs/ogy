"""Private gate temp entries are attributed only when their whole shape is known."""

import errno
import os
from pathlib import Path

import pytest
from scripts.temp_leftovers import main


def test_empty_directory_is_clean(tmp_path, capsys):
    assert main([str(tmp_path)]) == 0
    assert capsys.readouterr().out == "clean\n"


def test_empty_uv_lock_is_named(tmp_path, capsys):
    (tmp_path / "uv-94f240b4c28649e2.lock").touch()
    assert main([str(tmp_path)]) == 0
    assert capsys.readouterr().out == "'uv-94f240b4c28649e2.lock': left by every `uv run` step (uv's per-project lock, zero bytes)\n"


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
        ("gate-runner-python", "file"),
        ("gate-runner-python", "symlink"),
        ("node-compile-cache", "file"),
        ("node-compile-cache", "symlink"),
    ],
)
def test_unknown_leftovers_fail(tmp_path, capsys, name, kind):
    entry = tmp_path / name
    if kind == "directory":
        entry.mkdir()
    elif kind == "symlink":
        target = tmp_path.parent / f"{tmp_path.name}-target"
        if name in {"gate-runner-python", "node-compile-cache"}:
            target.mkdir()
            (target / f"{Path.cwd().name}-last-test.log").write_text("valid contents")
        else:
            target.touch()
        entry.symlink_to(target)
    else:
        entry.write_text("contents" if kind == "nonempty" else "")
    assert main([str(tmp_path)]) == 1
    assert capsys.readouterr().out == f"{name!a}: left by an unknown step\n"


@pytest.mark.parametrize("populated", [False, True])
@pytest.mark.parametrize("name,step", [("gate-runner-python", "root:test"), ("node-compile-cache", "ui:ui::build-check")])
def test_known_directory_is_named(tmp_path, capsys, name, step, populated):
    entry = tmp_path / name
    entry.mkdir()
    if populated:
        if name == "gate-runner-python":
            (entry / f"{Path.cwd().name}-last-test.log").write_text("compact log")
        else:
            nested = entry / "version" / "cache"
            nested.mkdir(parents=True)
            (nested / "compiled").write_bytes(b"cache")
            (entry / "empty").mkdir()
            (entry / "other").touch()
    assert main([str(tmp_path)]) == 0
    assert capsys.readouterr().out == f"{name!a}: left by {step}\n"


@pytest.mark.parametrize(
    "name,relative,kind",
    [
        ("gate-runner-python", "nested", "directory"),
        ("gate-runner-python", "other.log", "file"),
        ("gate-runner-python", f"{Path.cwd().name}-last-test.log", "symlink"),
        ("gate-runner-python", "pipe-last-test.log", "fifo"),
        ("node-compile-cache", "version/cache/link", "symlink"),
        ("node-compile-cache", "version/cache/pipe", "fifo"),
    ],
)
def test_malformed_directory_stays_unknown(tmp_path, capsys, name, relative, kind):
    entry = tmp_path / name
    entry.mkdir()
    unexpected = entry / relative
    unexpected.parent.mkdir(parents=True, exist_ok=True)
    if kind == "directory":
        unexpected.mkdir()
    elif kind == "symlink":
        target = tmp_path.parent / f"{tmp_path.name}-target"
        if name == "gate-runner-python":
            target.write_text("compact log")
        else:
            target.mkdir()
            (target / "compiled").write_bytes(b"cache")
        unexpected.symlink_to(target)
    elif kind == "fifo":
        os.mkfifo(unexpected)
    else:
        unexpected.touch()
    assert main([str(tmp_path)]) == 1
    assert capsys.readouterr().out == f"{name!a}: left by an unknown step\n"


@pytest.mark.parametrize("kind", ["missing", "file", "symlink"])
def test_invalid_directory_exits_two(tmp_path, capsys, kind):
    entry = tmp_path / "invalid"
    if kind == "file":
        entry.touch()
    elif kind == "symlink":
        target = tmp_path / "target"
        target.mkdir()
        entry.symlink_to(target, target_is_directory=True)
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


@pytest.mark.parametrize("extra", [f"not-{Path.cwd().name}-last-test.log", "-last-test.log"])
@pytest.mark.parametrize("with_correct_log", [False, True])
def test_additional_worktree_log_is_unknown(tmp_path, capsys, extra, with_correct_log):
    entry = tmp_path / "gate-runner-python"
    entry.mkdir()
    if with_correct_log:
        (entry / f"{Path.cwd().name}-last-test.log").touch()
    (entry / extra).touch()
    assert main([str(tmp_path)]) == 1
    assert capsys.readouterr().out == "'gate-runner-python': left by an unknown step\n"


def test_explicit_worktree_selects_exact_log(tmp_path, capsys):
    entry = tmp_path / "gate-runner-python"
    entry.mkdir()
    (entry / "selected-last-test.log").touch()
    assert main([str(tmp_path), "--worktree", "selected"]) == 0
    assert capsys.readouterr().out == "'gate-runner-python': left by root:test\n"
    assert main([str(tmp_path), "--worktree", "other"]) == 1
    assert capsys.readouterr().out == "'gate-runner-python': left by an unknown step\n"


@pytest.mark.parametrize("name", ["stray\nforged: left by root:test", os.fsdecode(b"stray-\xff")])
def test_unknown_name_is_one_ascii_line(tmp_path, monkeypatch, capsys, name):
    try:
        (tmp_path / name).touch()
    except OSError as error:
        if error.errno != errno.EILSEQ:
            raise
        pytest.skip("this filesystem refuses names that are not UTF-8 (APFS): the leftover cannot exist here")
    output_path = tmp_path.parent / f"{tmp_path.name}-output"
    with output_path.open("w", encoding="ascii", errors="strict") as output, monkeypatch.context() as patch:
        patch.setattr("sys.stdout", output)
        assert main([str(tmp_path)]) == 1
    assert output_path.read_text(encoding="ascii") == f"{name!a}: left by an unknown step\n"
    assert capsys.readouterr().out == ""


def test_empty_worktree_name_is_refused(tmp_path, capsys):
    """An empty --worktree would accept `-last-test.log`; it exits 2 instead."""
    (tmp_path / "gate-runner-python").mkdir()
    (tmp_path / "gate-runner-python" / "-last-test.log").touch()
    with pytest.raises(SystemExit) as exited:
        main([str(tmp_path), "--worktree", ""])
    assert exited.value.code == 2
    assert "must not be empty" in capsys.readouterr().err


def test_clean_compact_run_leaves_an_empty_runner_directory(tmp_path, capsys):
    """The compact runner discards its log on a clean run: the empty directory is still root:test's."""
    (tmp_path / "gate-runner-python").mkdir()
    assert main([str(tmp_path)]) == 0
    assert capsys.readouterr().out == "'gate-runner-python': left by root:test\n"
