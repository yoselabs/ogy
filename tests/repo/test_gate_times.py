"""Gate timing separates a queued run from CPU used by its tests (ogy-wkke)."""

import json
import os
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import pytest
from gate_runner_python.compact import Compact
from scripts.gate_times import main, newest_summary
from tests import session_timing

pytest_plugins = ["pytester"]


def timing_summary(root, seconds=15, *, window=True, status="pass"):
    step = {"status": status, "seconds": seconds, "log": "test.log"}
    if window:
        step.update(started=1000, finished=2000)
    summary = root / "summary.json"
    summary.write_text(json.dumps({"run": "current", "worktree": str(root), "steps": {"test": step}}))
    return summary


def timing_record(root, name="1-1000", *, started=1000, finished=1500, wall=12, user=31):
    directory = root / ".cache/pytest-timing"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{name}.json"
    path.write_text(
        json.dumps(
            {
                "run": name,
                "gate_run": "current",
                "started_ns": started * 10**9,
                "finished_ns": finished * 10**9,
                "wall": wall,
                "user": user,
                "system": 1,
            }
        )
    )
    return path


@pytest.mark.parametrize(("seconds", "wait"), [(620, 451), (169, 0), (168, 0)])
def test_test_step_reports_wait_and_cpu(tmp_path, capsys, seconds, wait):
    timing_record(tmp_path, wall=169, user=800.25)
    assert main(["--summary", str(timing_summary(tmp_path, seconds))]) == 0
    assert capsys.readouterr().out == f"test step {seconds}s = slot wait {wait}s + tests 169s (cpu user 800.25s)\n"


def test_multiple_pytest_stages_are_added(tmp_path, capsys):
    timing_record(tmp_path, wall=10, user=30)
    timing_record(tmp_path, "2-1000", wall=2, user=1)
    timing_record(tmp_path, "old", finished=999, wall=999, user=999)
    timing_record(tmp_path, "future", finished=2001, wall=999, user=999)
    timing_record(tmp_path, "overlap", started=999, finished=1500, wall=999, user=999)
    assert main(["--summary", str(timing_summary(tmp_path))]) == 0
    assert capsys.readouterr().out == "test step 15s = slot wait 3s + tests 12s (cpu user 31s)\n"


@pytest.mark.parametrize("second", ["missing", "temporary", "incomplete", "complete"])
def test_failed_step_requires_all_stage_records(tmp_path, capsys, second):
    """ogy-fslp: A finished first stage cannot account for an unfinished second stage."""
    timing_record(tmp_path)
    if second != "missing":
        path = timing_record(tmp_path, "second")
        if second == "temporary":
            path.rename(path.with_suffix(".tmp"))
        elif second == "incomplete":
            path.write_text('{"gate_run": "current"}')
    assert main(["--summary", str(timing_summary(tmp_path, status="FAIL"))]) == 0
    assert capsys.readouterr().out == "test step 15s = tests time unknown\n"


@pytest.mark.parametrize("failure", ["mkdir", "write_text", "replace"])
def test_timing_publication_failure_keeps_green_verdict(pytester, monkeypatch, failure):
    """ogy-fslp: Optional timing I/O cannot turn successful tests into a failed session."""
    monkeypatch.delenv(session_timing.OWNER, raising=False)
    pytester.makeconftest(f'''
        from pathlib import Path
        import pytest
        pytest_plugins = ["tests.session_timing"]
        @pytest.hookimpl(tryfirst=True)
        def pytest_unconfigure(config):
            original = Path.{failure}
            def fail(path, *args, **kwargs):
                if "pytest-timing" in path.parts:
                    raise OSError("unwritable cache")
                return original(path, *args, **kwargs)
            patch = pytest.MonkeyPatch()
            patch.setattr(Path, "{failure}", fail)
            config.add_cleanup(patch.undo)
    ''')
    pytester.makepyfile("def test_case(): pass")
    result = pytester.runpytest_inprocess("-p", "no:randomly", "-q")
    result.assert_outcomes(passed=1)
    assert result.ret == 0
    assert sum("timing warning:" in line for line in result.stdout.lines) == 1
    assert session_timing.OWNER not in os.environ


@pytest.mark.parametrize("problem", ["started-before", "reversed", "missing-start", "incomplete"])
def test_record_requires_complete_contained_interval(tmp_path, capsys, problem):
    path = timing_record(tmp_path, started=999 if problem == "started-before" else 1000)
    record = json.loads(path.read_text())
    if problem == "reversed":
        record["started_ns"] = record["finished_ns"] + 1
    if problem == "missing-start":
        del record["started_ns"]
    if problem == "incomplete":
        del record["finished_ns"]
    path.write_text(json.dumps(record))
    assert main(["--summary", str(timing_summary(tmp_path))]) == 0
    assert capsys.readouterr().out == "test step 15s = tests time unknown\n"


@pytest.mark.parametrize("gate_run", ["current", "other", None])
def test_gate_run_identity_must_match(tmp_path, capsys, gate_run):
    path = timing_record(tmp_path)
    record = json.loads(path.read_text())
    record.pop("gate_run")
    if gate_run is not None:
        record["gate_run"] = gate_run
    path.write_text(json.dumps(record))
    summary = timing_summary(tmp_path)
    body = json.loads(summary.read_text())
    body["run"] = "current"
    summary.write_text(json.dumps(body))
    assert main(["--summary", str(summary)]) == 0
    expected = "slot wait 3s + tests 12s (cpu user 31s)" if gate_run == "current" else "tests time unknown"
    assert capsys.readouterr().out == f"test step 15s = {expected}\n"


@pytest.mark.parametrize("run", [None, "", 42])
def test_summary_without_verifiable_run_is_unknown(tmp_path, capsys, run):
    """ogy-fslp: An overlapping session alone does not establish ownership."""
    path = timing_record(tmp_path)
    summary = timing_summary(tmp_path)
    body = json.loads(summary.read_text())
    if run is None:
        del body["run"]
    else:
        body["run"] = run
        record = json.loads(path.read_text())
        record["gate_run"] = run
        path.write_text(json.dumps(record))
    summary.write_text(json.dumps(body))
    assert main(["--summary", str(summary)]) == 0
    assert capsys.readouterr().out == "test step 15s = tests time unknown\n"


@pytest.mark.parametrize("killed", [False, True])
def test_collection_cannot_stand_in_for_test_stage(pytester, monkeypatch, capsys, killed):
    monkeypatch.delenv(session_timing.OWNER, raising=False)
    pytester.makeconftest('pytest_plugins = ["tests.session_timing"]')
    pytester.makepyfile("def test_case(): pass")
    pytester.runpytest_inprocess("--collect-only", "-p", "no:randomly", "-q")
    assert not list((pytester.path / ".cache/pytest-timing").glob("*.json"))
    if killed:
        directory = pytester.path / ".cache/pytest-timing"
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "unfinished.tmp").write_text('{"started_ns": 1000}')
    assert main(["--summary", str(timing_summary(pytester.path))]) == 0
    assert "tests time unknown" in capsys.readouterr().out


@pytest.mark.parametrize("layout", ["main", "linked"])
@pytest.mark.parametrize("owner", ["current", "other", "missing"])
def test_default_summary_validates_both_paths(tmp_path, layout, owner):
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    common = tmp_path / "main/.git" if layout == "linked" else checkout / ".git"
    own = common / "worktrees/lane" if layout == "linked" else common
    own.mkdir(parents=True)
    if layout == "linked":
        (own / "commondir").write_text("../..")
        (checkout / ".git").write_text(f"gitdir: {own}\n")
    for root in {own, common}:
        (root / "gate-logs").mkdir()
        body = {"current": {"worktree": str(checkout)}, "other": {"worktree": str(tmp_path)}, "missing": {}}[owner]
        (root / "gate-logs/summary.json").write_text(json.dumps(body))
    if owner == "current":
        assert newest_summary(checkout) == own / "gate-logs/summary.json"
        if layout == "linked":
            (own / "gate-logs/summary.json").unlink()
            assert newest_summary(checkout) == common / "gate-logs/summary.json"
    else:
        with pytest.raises(ValueError, match="no gate summary found for this worktree"):
            newest_summary(checkout)


@pytest.mark.parametrize("problem", ["missing", "old", "future", "no-window", "running", "malformed", "bad-window", "reversed-window"])
def test_unverified_timing_is_unknown(tmp_path, capsys, problem):
    record = timing_record(tmp_path, finished={"old": 999, "future": 2001}.get(problem, 1500))
    if problem == "missing":
        record.unlink()
    if problem == "malformed":
        record.write_text("{")
    # Compact can omit this line or replay it twice. Neither is timing evidence.
    (tmp_path / "test.log").write_text("ogy-test-time: tests wall 999s, cpu user 999s sys 1s\n" * 2)
    summary = timing_summary(tmp_path, window=problem != "no-window", status="running" if problem == "running" else "pass")
    if problem in {"bad-window", "reversed-window"}:
        body = json.loads(summary.read_text())
        body["steps"]["test"]["finished"] = "invalid" if problem == "bad-window" else 999
        summary.write_text(json.dumps(body))
    assert main(["--summary", str(summary)]) == 0
    assert capsys.readouterr().out == "test step 15s = tests time unknown\n"


@pytest.mark.parametrize("outcome", ["warnings", "failure"])
@pytest.mark.parametrize("workers", [0, 2])
def test_outer_timing_file_survives_compact(pytester, monkeypatch, outcome, workers):
    monkeypatch.delenv("OGY_PYTEST_TIMING_OWNER", raising=False)
    pytester.makeconftest('pytest_plugins = ["tests.session_timing"]')
    pytester.makepyfile(
        'import warnings\ndef test_case():\n    warnings.warn("example")\n'
        + ("    assert False\n" if outcome == "failure" else "    assert True\n")
    )
    result = pytester.runpytest_inprocess("-n", str(workers), "-p", "no:randomly", "-W", "default", "-q")
    result.assert_outcomes(**{"failed" if outcome == "failure" else "passed": 1})
    shown = []
    compact = Compact(shown.append, pytester.path / "compact.log")
    for line in result.stdout.lines:
        compact.feed(line + "\n")
    compact.finish()
    records = list((pytester.path / ".cache/pytest-timing").glob("*.json"))
    assert len(records) == 1
    record = json.loads(records[0].read_text())
    assert record["run"] == records[0].stem
    assert record["finished_ns"] >= record["started_ns"]
    assert record["wall"] > 0
    assert not list(records[0].parent.glob("*.tmp"))


def test_nested_inline_session_writes_no_timing(pytester):
    assert os.environ.get("OGY_PYTEST_TIMING_OWNER")
    pytester.makeconftest('pytest_plugins = ["tests.session_timing"]')
    pytester.makepyfile("def test_case(): pass")
    result = pytester.runpytest_inprocess("-p", "no:randomly", "-q")
    result.assert_outcomes(passed=1)
    assert not (pytester.path / ".cache/pytest-timing").exists()
    assert not any(line.startswith("ogy-test-time:") for line in result.stdout.lines)


def test_worker_session_writes_no_timing(pytester, monkeypatch):
    monkeypatch.delenv("OGY_PYTEST_TIMING_OWNER", raising=False)
    pytester.makeconftest("""
        pytest_plugins = ["tests.session_timing"]
        def pytest_configure(config):
            config.workerinput = {}
    """)
    pytester.makepyfile("def test_case(): pass")
    pytester.runpytest_inprocess("-p", "no:randomly", "-q").assert_outcomes(passed=1)
    assert not (pytester.path / ".cache/pytest-timing").exists()


def test_session_cpu_and_atomic_publication(tmp_path, monkeypatch, capsys):
    """Only a complete controller-plus-reaped-worker record becomes visible."""
    started = session_timing.Started(100, os.times_result((1, 2, 3, 4, 0)), 1000, "123-1000")
    config = SimpleNamespace(stash={session_timing.STARTED: started}, rootpath=tmp_path)
    monkeypatch.setattr(session_timing.time, "monotonic", lambda: 110)
    monkeypatch.setattr(session_timing.time, "time_ns", lambda: 2000)
    monkeypatch.setattr(session_timing.os, "times", lambda: os.times_result((2, 4, 8, 7, 0)))
    monkeypatch.setenv(session_timing.OWNER, started.run)
    monkeypatch.setenv("GATE_DETAIL_DIR", "/logs/current-gate")
    replace = Path.replace
    publications = []

    def publish(source, target):
        assert source.suffix == ".tmp"
        assert not target.exists()
        publications.append(json.loads(source.read_text()))
        return replace(source, target)

    monkeypatch.setattr(Path, "replace", publish)
    session_timing.pytest_unconfigure(cast("pytest.Config", config))
    assert capsys.readouterr().out == "ogy-test-time: tests wall 10.000s, cpu user 6.000s sys 5.000s\n"
    record = json.loads((tmp_path / ".cache/pytest-timing/123-1000.json").read_text())
    assert publications == [record]
    assert record == {
        "run": "123-1000",
        "started_ns": 1000,
        "finished_ns": 2000,
        "wall": 10,
        "user": 6,
        "system": 5,
        "gate_run": "current-gate",
    }
    assert session_timing.OWNER not in os.environ


def test_help_and_unknown_flag(capsys):
    with pytest.raises(SystemExit, match="0"):
        main(["--help"])
    assert "--summary" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="2"):
        main(["--unknown"])
