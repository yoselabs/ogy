"""The eval scripts are run directly (`python3 -I <script>`); each answers `--help` with its usage and refuses an unknown flag."""

import runpy
import sys
from pathlib import Path

import pytest

SCRIPTS = [
    "evals/blind.py",
    "evals/naming/v2/blind.py",
    "evals/naming/v2/blame-list.py",
    "evals/naming/v2/check-run.py",
    "evals/naming/v2/guess-rate.py",
    "evals/naming/v2/tally.py",
]
ROOT = Path(__file__).resolve().parents[1].parent


def run_script(script: str, flag: str, monkeypatch: pytest.MonkeyPatch) -> int:
    monkeypatch.setattr(sys, "argv", [script, flag])
    with pytest.raises(SystemExit) as stopped:
        runpy.run_path(str(ROOT / script), run_name="__main__")
    return int(stopped.value.code or 0)


@pytest.mark.parametrize("script", SCRIPTS)
def test_help_exits_zero_and_prints_usage(script: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_script(script, "--help", monkeypatch) == 0
    assert capsys.readouterr().out.startswith("usage:")


@pytest.mark.parametrize("script", SCRIPTS)
def test_unknown_flag_exits_two_and_writes_nothing(script: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    assert run_script(script, "--no-such-flag", monkeypatch) == 2
    assert list(tmp_path.iterdir()) == []


def test_both_blindings_name_the_runs_the_same_way(tmp_path: Path) -> None:
    """The v1 and v2 blinders share `assign`: the same seed and run count give the same blind names."""
    v1_runs, v2_runs = tmp_path / "v1", tmp_path / "v2"
    for folder, stems in ((v1_runs, ("A1", "A2", "B1")), (v2_runs, ("A-1", "A-2", "B-1"))):
        folder.mkdir()
        for stem in stems:
            (folder / f"{stem}.md").write_text(f"{stem}\n")
    runpy.run_path(str(ROOT / "evals/blind.py"))["main"](v1_runs, tmp_path / "o1", 7)
    runpy.run_path(str(ROOT / "evals/naming/v2/blind.py"))["main"](v2_runs, tmp_path / "o2", 7)
    names = [[line.split()[1] for line in (tmp_path / out / "map.txt").read_text().splitlines()] for out in ("o1", "o2")]
    assert names[0] == names[1]
    assert sorted(p.stem for p in (tmp_path / "o2" / "blind").glob("*.md")) == sorted(names[1])


def test_blame_list_reads_the_scorers_files_with_the_tally_parser(capsys: pytest.CaptureFixture[str]) -> None:
    scoring = ROOT / "evals/naming/v2/scoring/small"
    runpy.run_path(str(ROOT / "evals/naming/v2/blame-list.py"))["main"](scoring, ROOT / "evals/naming/v2/runs/small")
    out = capsys.readouterr().out
    assert "  s1: " in out
    assert "  row: " in out


@pytest.mark.parametrize("script", ["evals/blind.py", "evals/naming/v2/blind.py"])
def test_blinding_an_empty_runs_folder_refuses_and_writes_nothing(script: str, tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    runs.mkdir()
    with pytest.raises(SystemExit, match="no run files"):
        runpy.run_path(str(ROOT / script))["main"](runs, tmp_path / "out", 7)
    assert not (tmp_path / "out").exists()
