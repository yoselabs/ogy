"""Gate timing separates a queued run from CPU used by its tests (ogy-wkke)."""

import json
import os
from typing import cast

import pytest
from gate_runner_python.compact import Compact
from tests import session_timing
from tools.gate_times import main, newest_summary

pytest_plugins = ["pytester"]


@pytest.mark.parametrize(("seconds", "wait"), [(620, 451), (169, 0), (168, 0)])
def test_test_step_reports_wait_and_cpu(tmp_path, capsys, seconds, wait):
    (tmp_path / "test.log").write_text("ogy-test-time: tests wall 169.000s, cpu user 800.250s sys 2.000s\n")
    summary = tmp_path / "summary.json"
    summary.write_text(json.dumps({"steps": {"test": {"status": "pass", "seconds": seconds, "log": "test.log"}}}))
    assert main(["--summary", str(summary)]) == 0
    assert capsys.readouterr().out == f"test step {seconds}s = slot wait {wait}s + tests 169s (cpu user 800.25s)\n"


def test_multiple_pytest_stages_are_added(tmp_path, capsys):
    log = tmp_path / "test.log"
    log.write_text("ogy-test-time: tests wall 10s, cpu user 30s sys 1s\nogy-test-time: tests wall 2s, cpu user 1s sys 0s\n")
    summary = tmp_path / "summary.json"
    summary.write_text(json.dumps({"steps": {"test": {"status": "pass", "seconds": 15, "log": str(log)}}}))
    assert main(["--summary", str(summary)]) == 0
    assert capsys.readouterr().out == "test step 15s = slot wait 3s + tests 12s (cpu user 31s)\n"


@pytest.mark.parametrize("fallback_owner", ["current", "main", "missing"])
def test_default_summary_follows_worktree_and_common_directory(tmp_path, fallback_owner):
    common = tmp_path / "main/.git"
    own = common / "worktrees/lane"
    own.mkdir(parents=True)
    (own / "commondir").write_text("../..")
    checkout = tmp_path / "lane"
    checkout.mkdir()
    (checkout / ".git").write_text(f"gitdir: {own}\n")
    for root in (own, common):
        (root / "gate-logs").mkdir()
        (root / "gate-logs/summary.json").write_text("{}")
    older = own / "gate-logs/summary.json"
    newer = common / "gate-logs/summary.json"
    os.utime(older, ns=(1, 1))
    os.utime(newer, ns=(2, 2))
    owner = {"current": {"worktree": str(checkout)}, "main": {"worktree": str(common.parent)}, "missing": {}}[fallback_owner]
    newer.write_text(json.dumps(owner))
    assert newest_summary(checkout) == older
    older.unlink()
    if fallback_owner == "current":
        assert newest_summary(checkout) == newer
    else:
        with pytest.raises(ValueError, match="no gate summary found for this worktree"):
            newest_summary(checkout)


def test_session_cpu_includes_controller_and_reaped_workers(monkeypatch, capsys):
    config = type("Config", (), {"stash": {session_timing.STARTED: session_timing.Started(100, os.times_result((1, 2, 3, 4, 0)))}})()
    monkeypatch.setattr(session_timing.time, "monotonic", lambda: 110)
    monkeypatch.setattr(session_timing.os, "times", lambda: os.times_result((2, 4, 8, 7, 0)))
    session_timing.pytest_unconfigure(cast("pytest.Config", config))
    assert capsys.readouterr().out == "ogy-test-time: tests wall 10.000s, cpu user 6.000s sys 5.000s\n"


def test_failed_session_timing_survives_gate_compaction(pytester):
    pytester.makeconftest('pytest_plugins = ["tests.session_timing"]')
    pytester.makepyfile('import pytest\n@pytest.mark.parametrize("case", range(6))\ndef test_failure(case):\n    assert case < 0\n')
    result = pytester.runpytest_inprocess("-p", "no:randomly", "-q")
    result.assert_outcomes(failed=6)
    lines = result.stdout.lines
    timing = [line for line in lines if line.startswith("ogy-test-time:")]
    assert len(timing) == 1
    assert lines.index(timing[0]) > next(i for i, line in enumerate(lines) if "6 failed" in line)
    shown = []
    compact = Compact(shown.append, pytester.path / "failed.log")
    for line in lines:
        compact.feed(line + "\n")
    compact.finish()
    assert timing[0] + "\n" in shown


def test_traceback_timing_literal_is_ignored(tmp_path, capsys):
    (tmp_path / "test.log").write_text(
        '> log.write_text("ogy-test-time: tests wall 999s, cpu user 999s sys 1s")\n'
        "E   AssertionError: ogy-test-time: tests wall 999s, cpu user 999s sys 1s\n"
        "ogy-test-time: tests wall 2s, cpu user 3s sys 1s\n"
    )
    summary = tmp_path / "summary.json"
    summary.write_text(json.dumps({"steps": {"test": {"status": "FAIL", "seconds": 5, "log": "test.log"}}}))
    assert main(["--summary", str(summary)]) == 0
    assert capsys.readouterr().out == "test step 5s = slot wait 3s + tests 2s (cpu user 3s)\n"


def test_help_and_unknown_flag(capsys):
    with pytest.raises(SystemExit, match="0"):
        main(["--help"])
    assert "--summary" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="2"):
        main(["--unknown"])


@pytest.mark.parametrize("status", ["skipped", "running", "pass"])
def test_missing_timing_is_an_error(tmp_path, capsys, status):
    (tmp_path / "test.log").write_text("older run without timing\n")
    summary = tmp_path / "summary.json"
    summary.write_text(json.dumps({"steps": {"test": {"status": status, "seconds": 10, "log": "test.log"}}}))
    with pytest.raises(SystemExit, match="1"):
        main(["--summary", str(summary)])
    assert "gate-times:" in capsys.readouterr().err
