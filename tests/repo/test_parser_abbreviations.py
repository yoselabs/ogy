"""Repository-wide exact-flag guards, independent of the retiring tracker runner."""

import argparse
import ast
lazy from pathlib import Path

import pytest

from ogy.adapters import cli as v3_cli


def _abbreviating_parsers(source: str) -> list[int]:
    tree = ast.parse(source)
    names = {"ArgumentParser", "add_parser"}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "argparse":
            names.update(alias.asname or alias.name for alias in node.names if alias.name == "ArgumentParser")
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Attribute) and node.value.attr in names:
            names.update(target.id for target in node.targets if isinstance(target, ast.Name))
    return [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and (
            (isinstance(node.func, ast.Attribute) and node.func.attr in names)
            or (isinstance(node.func, ast.Name) and node.func.id in names)
        )
        and not any(
            keyword.arg == "allow_abbrev" and isinstance(keyword.value, ast.Constant) and keyword.value.value is False
            for keyword in node.keywords
        )
    ]


def test_all_parser_constructors_disable_abbreviations() -> None:
    """ogy-fi13: Every root and subparser in the command trees requires exact flags."""
    root = Path(__file__).resolve().parents[2]
    violations = [
        f"{path.relative_to(root)}:{line}"
        for directory in ("src", "scripts")
        for path in (root / directory).rglob("*.py")
        for line in _abbreviating_parsers(path.read_text())
    ]
    assert not violations, violations


def test_shared_parser_helpers_disable_abbreviations() -> None:
    assert_parsers_disable_abbreviations([v3_cli.build().parser(prog="ogy")])


def assert_parsers_disable_abbreviations(pending: list[argparse.ArgumentParser]) -> None:
    while pending:
        parser = pending.pop()
        assert parser.allow_abbrev is False, parser.prog
        for action in parser._actions:
            if isinstance(action.choices, dict):
                pending.extend(child for child in action.choices.values() if isinstance(child, argparse.ArgumentParser))


@pytest.mark.parametrize(
    "source",
    [
        "argparse.ArgumentParser()",
        "ArgumentParser(allow_abbrev=True)",
        "commands.add_parser('write')",
        "from argparse import ArgumentParser as Parser\nParser()",
        "add = root.add_subparsers().add_parser\nadd('write')",
    ],
)
def test_parser_guard_detects_missing_or_enabled_abbreviations(source: str) -> None:
    assert _abbreviating_parsers(source)
