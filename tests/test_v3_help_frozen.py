"""The exact --help text of the v3 root parser and of each verb is frozen (ogy-9yye).

A golden file per help lives in tests/golden/v3-help; `OGY_WRITE_GOLDENS=1 pytest tests/test_v3_help_frozen.py` rewrites them,
and the diff is the review.
"""

import argparse
import os
from pathlib import Path

import pytest

from ogy.v3 import cli

GOLDENS = Path(__file__).parent / "golden/v3-help"
VERBS = sorted(cli.MODULES)


def help_of(name: str, monkeypatch: pytest.MonkeyPatch) -> str:
    for key, value in {"COLUMNS": "100", "NO_COLOR": "1", "PYTHON_COLORS": "0"}.items():
        monkeypatch.setenv(key, value)
    if name in {"root", "root-repository"}:
        return cli.parser(repository=name == "root-repository").format_help()
    root = cli.parser(repository=False)
    verbs = next(action for action in root._actions if isinstance(action, argparse._SubParsersAction))
    return str(verbs.choices[name].format_help())


@pytest.mark.parametrize("name", ["root", "root-repository", *VERBS])
def test_help_text_is_frozen(name, monkeypatch):
    text = help_of(name, monkeypatch)
    golden = GOLDENS / f"{name}.txt"
    if os.environ.get("OGY_WRITE_GOLDENS"):
        golden.write_text(text)
    assert text == golden.read_text()


def test_every_verb_has_a_golden_and_no_golden_is_orphaned():
    assert {path.stem for path in GOLDENS.glob("*.txt")} == {"root", "root-repository", *VERBS}
