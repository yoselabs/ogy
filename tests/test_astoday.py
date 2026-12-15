"""An option that keeps things as they are names what holds today, and on a decision answered already sets what the answer in
force sets (rule software/ontology/rule/as-today-names-what-holds): checked at the put that writes it."""

import json
lazy from pathlib import Path

import any_yaml
import pytest
from tests.test_writes import OPTIONS, put, w
from tests.v1_fixtures import REASON, seen

from ogy import cli

FEE = "product/app/decision/fee-amount"
SAID = ("--said", "Two", "--where", "ai:claude/1", "--at", "2026-11-12T10:05:00+01:00")


@pytest.fixture
def answered(repo: Path) -> Path:
    """The fee question, answered `two` (the fee is 2)."""
    code, lines = put(
        repo, FEE, because=[REASON], question="How much?", options=any_yaml.load(OPTIONS), proposal={"chose": "two", "why": "w"}
    )
    assert code == cli.OK, lines
    assert w(repo, "answer", FEE, "two", *SAID, "--seen", seen(repo, FEE))[0] == cli.OK
    return repo


def keep(repo: Path, keeps: object, value: int) -> tuple[int, list[str]]:
    option = {"label": "As today", "decided": "The fee stays as it is.", "sets": {"product/app/quantity/fee": {"is": value}}}
    return w(repo, "put", json.dumps({"address": f"{FEE}/option/keep", **option, "keeps": keeps}))


def test_an_as_today_option_sets_what_the_answer_in_force_sets(answered: Path) -> None:
    code, lines = keep(answered, [FEE], 1)  # the older value: refused
    assert code == cli.REFUSED, lines
    assert f"{FEE}/option/keep keeps things as they are (`keeps`) but sets other values than two" in " ".join(lines), lines
    code, lines = keep(answered, [FEE], 2)
    assert code == cli.OK, lines


@pytest.mark.parametrize(
    ("keeps", "ok"),
    [
        (["none"], True),
        (["code:app.py#lend"], True),
        (["none", FEE], False),  # none stands alone
        (["product/app/quantity/fee"], False),  # a quantity is no decision, rule or source
        (["product/app/decision/nowhere"], False),
    ],
)
def test_keeps_names_a_decision_a_rule_a_source_or_none(answered: Path, keeps: list[str], ok: bool) -> None:
    code, lines = keep(answered, keeps, 2)
    assert (code == cli.OK) is ok, lines


def test_an_option_without_keeps_is_not_read(answered: Path) -> None:
    option = {"label": "Three", "decided": "The fee is three.", "sets": {"product/app/quantity/fee": {"is": 3}}}
    code, lines = w(answered, "put", json.dumps({"address": f"{FEE}/option/three", **option}))
    assert code == cli.OK, lines
