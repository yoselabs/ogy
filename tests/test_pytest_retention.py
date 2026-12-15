"""A gate run keeps no pytest temporary folders in the shared RAM disk (ogy-oeuvl)."""

import tomllib
from pathlib import Path


def test_pytest_keeps_no_temporary_folders_but_a_failed_tests_own() -> None:
    ini = tomllib.loads((Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["pytest"][
        "ini_options"
    ]
    assert ini["tmp_path_retention_count"] == 0
    assert ini["tmp_path_retention_policy"] == "failed"
