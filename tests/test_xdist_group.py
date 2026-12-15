"""Marker groups remain together with pytest 9.2 and xdist 3.8 (ogy-osfw)."""

import pytest
from tests import conftest

from ogy import junit

pytest_plugins = ["pytester"]


@pytest.mark.parametrize("phase", ["setup", "teardown"])
def test_grouped_crash_retry_cannot_prove_green(pytester: pytest.Pytester, phase: str) -> None:
    """ogy-4cbh: Given a first-attempt crash, a passing retry still fails the proof."""
    pytester.makeconftest(
        """
        pytest_plugins = ["tests.xdist_groups"]

        def pytest_handlecrashitem(crashitem, report, sched):
            # Model a rerun plugin overriding xdist's initial failed outcome.
            report.outcome = "rerun"
        """
    )
    pytester.makepyfile(
        test_grouped=f"""
        import os
        from pathlib import Path
        import pytest

        @pytest.fixture
        def crashes():
            marker = Path({str(pytester.path / "attempted")!r})
            first = not marker.exists()
            marker.touch()
            if {phase == "setup"!r} and first:
                os._exit(1)
            yield
            if {phase == "teardown"!r} and first:
                os._exit(1)

        @pytest.mark.xdist_group("shared0")
        def test_case0(crashes):
            pass
        """
    )
    report = pytester.path / "report.xml"
    result = pytester.runpytest_inprocess("-n", "2", "--dist=loadgroup", "-p", "no:randomly", "-q", f"--junitxml={report}")
    result.assert_outcomes(failed=1, passed=1 if phase == "setup" else 2)
    assert result.ret == pytest.ExitCode.TESTS_FAILED
    parsed = junit.parse(report.read_text())
    assert any(case.name == "test_case0" and case.outcome == junit.Outcome.GREEN for case in parsed.cases)
    assert junit.outcome("test_grouped.py::test_case0", parsed)[0] != junit.Outcome.GREEN


@pytest.mark.parametrize("char", ["@", "[", "]"])
def test_group_name_with_xdist_separator_is_refused(pytester: pytest.Pytester, char: str) -> None:
    """ogy-4cbh: A group name xdist would split or merge fails collection, naming test and group."""
    pytester.makeconftest('pytest_plugins = ["tests.xdist_groups"]')
    pytester.makepyfile(
        test_named=f"""
        import pytest

        @pytest.mark.xdist_group({"db" + char + "east"!r})
        def test_named():
            pass
        """
    )
    result = pytester.runpytest_inprocess("-p", "no:randomly", "-q")
    assert result.ret != pytest.ExitCode.OK
    message = result.stderr.str()
    assert "test_named.py::test_named" in message
    assert f"xdist_group name 'db{char}east'" in message


def test_group_name_is_not_refused_on_plain_load_workers(pytester: pytest.Pytester) -> None:
    """ogy-4cbh: Plain --dist=load ignores groups; a worker must not raise and break scheduling."""
    pytester.makeconftest('pytest_plugins = ["tests.xdist_groups"]')
    pytester.makepyfile(
        test_named="""
        import pytest

        @pytest.mark.xdist_group("db@east")
        def test_named():
            pass
        """
    )
    result = pytester.runpytest_inprocess("-n", "2", "--dist=load", "-p", "no:randomly", "-q")
    assert "INTERNALERROR" not in result.stdout.str() + result.stderr.str()
    result.assert_outcomes(passed=1)


@pytest.mark.parametrize("marker", ['"db@east"', '"db@east", name="safe"'])
def test_refused_group_name_is_reported_under_loadgroup(pytester: pytest.Pytester, marker: str) -> None:
    """ogy-4cbh: The refusal reaches the controller as a diagnostic, not an internal error."""
    pytester.makeconftest('pytest_plugins = ["tests.xdist_groups"]')
    pytester.makepyfile(
        test_named="""
        import pytest

        @pytest.mark.xdist_group(MARKER)
        def test_named():
            pass
        """.replace("MARKER", marker)
    )
    result = pytester.runpytest_inprocess("-n", "2", "--dist=loadgroup", "-p", "no:randomly", "-q")
    output = result.stdout.str() + result.stderr.str()
    assert result.ret == pytest.ExitCode.USAGE_ERROR
    assert "INTERNALERROR" not in output
    assert "ValueError" not in output
    assert "test_named.py::test_named" in output
    assert "xdist_group name 'db@east'" in output


def test_marker_group_executes_on_one_worker(pytester: pytest.Pytester) -> None:
    assert "tests.xdist_groups" in conftest.pytest_plugins
    pytester.makeconftest('pytest_plugins = ["tests.xdist_groups"]')
    pytester.makepyfile(
        f"""
        from pathlib import Path
        import pytest

        @pytest.mark.xdist_group("shared-input")
        @pytest.mark.parametrize("name", ["first", "second"])
        def test_records_worker(name, worker_id):
            assert worker_id != "master"
            Path({str(pytester.path)!r}, name).write_text(worker_id)

        @pytest.mark.xdist_group("control")
        def test_control_worker(worker_id):
            Path({str(pytester.path)!r}, "control").write_text(worker_id)
        """
    )
    result = pytester.runpytest_inprocess("-n", "2", "--dist=loadgroup", "-p", "no:randomly", "-q")
    result.assert_outcomes(passed=3)
    assert (pytester.path / "first").read_text() == (pytester.path / "second").read_text()
    assert (pytester.path / "control").read_text() != (pytester.path / "first").read_text()


def test_grouped_failure_keeps_junit_identity(pytester: pytest.Pytester) -> None:
    """ogy-osfw: A grouped failure remains RED when matched to its proof item."""
    pytester.makeconftest('pytest_plugins = ["tests.xdist_groups"]')
    pytester.makepyfile(
        test_grouped="""
        import pytest
        @pytest.mark.xdist_group("control")
        def test_bar():
            assert False
        @pytest.mark.xdist_group("control")
        @pytest.mark.parametrize("value", [1, 2])
        def test_values(value):
            assert value < 0
    """
    )
    report = pytester.path / "report.xml"
    result = pytester.runpytest_inprocess("-n", "2", "--dist=loadgroup", "-p", "no:randomly", "-q", f"--junitxml={report}")
    result.assert_outcomes(failed=3)
    parsed = junit.parse(report.read_text())
    assert [case.name for case in parsed.cases] == ["test_bar", "test_values[1]", "test_values[2]"]
    assert junit.outcome("test_grouped.py::test_bar", parsed)[0] == junit.Outcome.RED
    assert junit.outcome("test_grouped.py::test_values", parsed)[0] == junit.Outcome.RED


@pytest.mark.parametrize("parameterized", [False, True])
@pytest.mark.parametrize("grouped", [None, "shared"])
def test_grouped_teardown_crash_keeps_junit_identity(pytester: pytest.Pytester, parameterized: bool, grouped: str | None) -> None:
    """ogy-fslp: A controller crash report overrides the worker's green call."""
    pytester.makeconftest(
        """
        pytest_plugins = ["tests.xdist_groups"]

        def pytest_handlecrashitem(crashitem, report, sched):
            # Model a rerun plugin overriding xdist's initial failed outcome.
            report.outcome = "rerun"
        """
    )
    parameter = '@pytest.mark.parametrize("value", ["mail@host"])' if parameterized else ""
    group = f"@pytest.mark.xdist_group({grouped!r})" if grouped else ""
    pytester.makepyfile(
        test_grouped=f"""
        import os
        import pytest

        @pytest.fixture
        def crashes():
            yield
            os._exit(1)

        {group}
        {parameter}
        def test_bar(crashes{", value" if parameterized else ""}):
            pass
        """
    )
    report = pytester.path / "report.xml"
    result = pytester.runpytest_inprocess(
        "-n", "2", "--dist=loadgroup", "--max-worker-restart=0", "-p", "no:randomly", "-q", f"--junitxml={report}"
    )
    result.assert_outcomes(passed=1, failed=1)
    parsed = junit.parse(report.read_text())
    name = "test_bar[mail@host]" if parameterized else "test_bar"
    assert junit.outcome("test_grouped.py::test_bar", parsed)[0] == junit.Outcome.RED
    assert {case.name for case in parsed.cases} == {name}
