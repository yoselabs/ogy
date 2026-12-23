"""The exact --help text of the v3 root parser and of each verb is frozen (ogy-9yye).

A golden file per help lives in tests/golden/v3-help; `OGY_WRITE_GOLDENS=1 pytest tests/adapters/test_v3_help_frozen.py` rewrites them,
and the diff is the review.
"""

import argparse
import os
from pathlib import Path

import pytest
from verb_cli.testing import assert_help_tree

from ogy.adapters import cli

GOLDENS = Path(__file__).parents[1] / "golden/v3-help"


def verb_parsers() -> dict[str, argparse.ArgumentParser]:
    root = cli.build().parser(prog="ogy")
    verbs = next(action for action in root._actions if isinstance(action, argparse._SubParsersAction))
    return dict(verbs.choices)


VERBS = sorted(verb_parsers())


def help_of(name: str, monkeypatch: pytest.MonkeyPatch) -> str:
    for key, value in {"COLUMNS": "100", "NO_COLOR": "1", "PYTHON_COLORS": "0"}.items():
        monkeypatch.setenv(key, value)
    if name == "root":
        return cli.build().parser(prog="ogy").format_help()
    return verb_parsers()[name].format_help()


@pytest.mark.parametrize("name", ["root", *VERBS])
def test_help_text_is_frozen(name, monkeypatch):
    text = help_of(name, monkeypatch)
    golden = GOLDENS / f"{name}.txt"
    if os.environ.get("OGY_WRITE_GOLDENS"):
        golden.write_text(text)
    assert text == golden.read_text()


def test_every_verb_has_a_golden_and_no_golden_is_orphaned():
    assert {path.stem for path in GOLDENS.glob("*.txt")} == {"root", *VERBS}


def test_every_option_and_verb_has_help():
    assert_help_tree(cli.build().parser(prog="ogy"))
