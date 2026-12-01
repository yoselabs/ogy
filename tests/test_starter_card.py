"""From `ogy init` and the person's one sentence to a valid starter card: the recipe AGENTS.md prints is put as printed, the
owner answers a reading, the goal gets its `because` and the card moves out of the inbox (decisions
product/inspection/decision/starter-card, card-area, card-readings, pain-with-goal, relayed-why, relayed-reason-wait)."""

import json
import os
import re
lazy from pathlib import Path

import pytest
from git_porcelain import run_git
from tests.conftest import ogy

from ogy import cli

CARD, PAIN, GOAL = "product/inbox/decision/checkout-broken", "product/inbox/pain/checkout-fails", "product/inbox/goal/checkout-works"
WHERE = ("--where", "ai:test/1")


def _fresh(tmp_path: Path) -> list[object]:
    """An empty repository after `ogy init`, and the starter card its AGENTS.md prints, parsed as it would be put."""
    run_git(tmp_path, "init", "-q", "-b", "main", ambient=os.environ)
    assert cli.run(["--repo", str(tmp_path), "init", "--land", "main"])[0] == cli.OK
    text = (tmp_path / "AGENTS.md").read_text()
    found = re.search(r"put '(\[\{\"address\": \"product/inbox/area/inbox\".*?\])'`", text, re.DOTALL)
    assert found is not None, "AGENTS.md prints no starter card"
    records = json.loads(found.group(1))
    assert isinstance(records, list)
    return records


def test_a_fresh_init_and_the_printed_starter_card_pass_check(tmp_path: Path) -> None:
    records = _fresh(tmp_path)
    code, lines = ogy(tmp_path, "--rev", ".", "put", json.dumps(records))
    assert code == cli.OK, lines
    assert lines[-1].startswith(f"do now (owner): answer {CARD} in ogy review"), lines  # the why waits on the owner
    assert ogy(tmp_path, "--rev", ".", "check") == (cli.OK, ["ok"])


@pytest.mark.parametrize(
    ("reading", "because", "kept"),
    [
        ("pain", [PAIN.replace("inbox", "shop")], ["pain/checkout-fails", "goal/checkout-works"]),
        ("relayed", ["unknown"], ["goal/checkout-works"]),
        ("task", None, []),
    ],
)
def test_each_reading_answered_moves_out_of_the_inbox_and_checks_clean(
    tmp_path: Path, reading: str, because: list[str] | None, kept: list[str]
) -> None:
    assert ogy(tmp_path, "--rev", ".", "put", json.dumps(_fresh(tmp_path)))[0] == cli.OK
    said = ("--said", "Read it so", *WHERE, "--decided", f"The sentence checkout is broken is read as {reading}.")
    assert ogy(tmp_path, "--rev", ".", "answer", CARD, reading, *said)[0] == cli.OK
    assert ogy(tmp_path, "--rev", ".", "put", json.dumps([{"address": "product/shop/area/shop", "says": "Buying."}]))[0] == cli.OK
    for address in [CARD, *(f"product/inbox/{rest}" for rest in kept)]:
        assert ogy(tmp_path, "--rev", ".", "move", address, "shop")[0] == cli.OK
    if because:
        goal = {"address": "product/shop/goal/checkout-works", "because": because}
        assert ogy(tmp_path, "--rev", ".", "put", json.dumps([goal]))[0] == cli.OK
    assert ogy(tmp_path, "--rev", ".", "check") == (cli.OK, ["ok"])
    shown = [ogy(tmp_path, "--rev", ".", "show", address) for address in (CARD, PAIN, GOAL)]
    # the inbox holds no entry; an address the answer said no to stays named, as not existing, by the moved card
    assert all(code == cli.NOT_FOUND or ": does not exist: decided no in " in lines[0] for code, lines in shown), shown
    side = ogy(tmp_path, "--rev", ".", "work")[1][-2]
    owed = "waiting on the owner, not stopping: 1 relayed reason(s) owed (because: [unknown])"
    assert (side == owed) is (reading == "relayed"), side  # the owed reason rides on the side line and stops nothing


def test_an_owed_reason_is_no_evidence_without_the_card(tmp_path: Path) -> None:
    _fresh(tmp_path)
    goal = {"address": "product/shop/goal/lend", "says": "Members borrow tools.", "because": ["unknown"]}
    area = {"address": "product/shop/area/shop", "says": "Lending."}
    code, lines = ogy(tmp_path, "--rev", ".", "put", json.dumps([area, goal]))
    assert code == cli.REFUSED and "`because: [unknown]` is a relayed reason owed, not evidence" in " ".join(lines), lines
