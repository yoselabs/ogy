"""Decision software/writes/decision/new-field-declared-and-linted, option `declared-on-option`: an option that adds a field to a
kind declares it in `declares`; the put adds it to that kind in memory and lints the kinds, and refuses a put whose declared
field fails the lint. An option without `declares` is unaffected."""

import json
lazy from pathlib import Path

from tests.test_writes import tree, w
from tests.v1_fixtures import REASON

from ogy import cli

ASK = "product/app/decision/new-field"


def _decision(declares: object | None) -> dict[str, object]:
    option: dict[str, object] = {"label": "Add", "decided": "A capability gets a field.", "sets": {"product/app/capability/x": None}}
    if declares is not None:
        option["declares"] = declares
    return {
        "address": ASK,
        "because": [REASON],
        "question": "Does a capability get a field?",
        "options": {"add": option},
        "proposal": {"chose": "add", "why": "w"},
    }


def test_a_declared_field_that_passes_the_lint_is_written(repo: Path) -> None:
    code, lines = w(repo, "put", json.dumps(_decision({"capability": {"colour": {"type": "text", "note": True}}})))
    assert code == cli.OK, lines


def test_a_declared_field_that_fails_the_lint_is_refused_and_nothing_is_written(repo: Path) -> None:
    before = tree(repo)
    bad = {"capability": {"owner-of": {"type": "link", "to": ["no-such-kind"]}}}
    code, lines = w(repo, "put", json.dumps(_decision(bad)))
    assert code == cli.REFUSED and any("declares" in line for line in lines), lines
    assert tree(repo) == before
    code, lines = w(repo, "put", json.dumps(_decision({"no-such-kind": {"colour": {"type": "text"}}})))
    assert code == cli.REFUSED and any("no kind" in line for line in lines), lines


def test_an_option_without_declares_is_unaffected(repo: Path) -> None:
    code, lines = w(repo, "put", json.dumps(_decision(None)))
    assert code == cli.OK, lines
