"""Canonical test YAML writes use shelf's exact replacement (ogy-pf6w)."""

import ast
from pathlib import Path

import pytest


def dumped_text_writes(source: str) -> list[int]:
    tree = ast.parse(source)
    modules = {"any_yaml"}
    dumps = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.asname or alias.name for alias in node.names if alias.name == "any_yaml")
        elif isinstance(node, ast.ImportFrom) and node.module == "any_yaml":
            dumps.update(alias.asname or alias.name for alias in node.names if alias.name == "dump")
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute) or node.func.attr != "write_text":
            continue
        values = [*node.args, *(keyword.value for keyword in node.keywords if keyword.arg == "data")]
        for value in values:
            if not isinstance(value, ast.Call):
                continue
            function = value.func
            if (isinstance(function, ast.Name) and function.id in dumps) or (
                isinstance(function, ast.Attribute)
                and function.attr == "dump"
                and isinstance(function.value, ast.Name)
                and function.value.id in modules
            ):
                found.append(node.lineno)
    return found


def test_test_yaml_writes_use_exact_replacement():
    violations = {
        str(path): lines for path in Path("tests").rglob("*.py") if (lines := dumped_text_writes(path.read_text(encoding="utf-8")))
    }
    assert not violations, violations


@pytest.mark.parametrize(
    "source",
    [
        "path.write_text(any_yaml.dump(data))",
        "path.write_text(\n    any_yaml.dump(\n        data\n    )\n)",
        "import any_yaml as yaml\npath.write_text(yaml.dump(data), encoding='utf-8')",
        "from any_yaml import dump as encode\npath.write_text(data=encode(data))",
    ],
)
def test_dumped_write_guard_detects_violations(source):
    assert dumped_text_writes(source)


@pytest.mark.parametrize("source", ["any_yaml.replace(path, data)", "path.write_text('malformed: [')", "any_yaml.write(path, data)"])
def test_dumped_write_guard_allows_other_writes(source):
    assert not dumped_text_writes(source)


def test_yaml_write_guard_fails_on_planted_violation(tmp_path, monkeypatch):
    """The repository guard itself goes red when a new multiline dumped write is planted."""
    monkeypatch.chdir(tmp_path)
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_example.py").write_text("path.write_text(\n    any_yaml.dump(data)\n)\n")
    with pytest.raises(AssertionError, match=r"test_example\.py"):
        test_test_yaml_writes_use_exact_replacement()
