"""Marker groups remain together with pytest 9.2 and xdist 3.8 (ogy-osfw)."""

from tests import conftest
lazy import pytest

pytest_plugins = ["pytester"]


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
