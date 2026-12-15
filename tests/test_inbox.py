"""Decision software/checks/decision/inbox-empties: an answered starter card, and what its answer wrote, left in the inbox is
work; `ogy move` takes the card's null addresses out of the inbox with it, and no empty list file stays behind (ogy-pdxy)."""

import json
lazy from pathlib import Path

from tests.conftest import commit
from tests.test_starter_card import CARD, GOAL, _fresh
from tests.v1_fixtures import ogy, write

from ogy import cli

SHOP = "product/shop"


def w(repo: Path, *argv: str) -> tuple[int, list[str]]:
    return write(repo, "--rev", ".", *argv)


def _left(repo: Path) -> list[str]:
    return sorted(line.split()[1] for line in w(repo, "work")[1] if line.startswith("inbox-left: "))


def _relayed(repo: Path) -> None:
    """The printed starter card, answered `relayed`: the pain is said no to, the goal is written in the inbox."""
    assert w(repo, "put", json.dumps(_fresh(repo)))[0] == cli.OK
    assert _left(repo) == []  # waiting for its answer: the inbox is its place
    commit(repo, "the card")  # committed: the answer records the pain it removes in the inbox ledger
    said = ("--said", "Given to me", "--where", "ai:test/1", "--decided", "The sentence is relayed.")
    assert w(repo, "answer", CARD, "relayed", *said)[0] == cli.OK
    shop = [{"address": GOAL, "because": ["unknown"]}, {"address": f"{SHOP}/area/shop", "says": "Buying."}]
    assert w(repo, "put", json.dumps(shop))[0] == cli.OK


def test_an_answered_card_left_in_the_inbox_is_work_until_it_moves_with_its_nulls(tmp_path: Path) -> None:
    _relayed(tmp_path)
    assert _left(tmp_path) == [CARD, GOAL]
    assert not (tmp_path / "docs/kb/product/inbox/pains.yml").exists()  # the pain said no to leaves no empty list file
    assert w(tmp_path, "check") == (cli.OK, ["ok"])
    assert w(tmp_path, "move", CARD, "shop")[0] == cli.OK
    card = (tmp_path / f"docs/kb/{SHOP}/decision/checkout-broken.yml").read_text()
    assert "product/inbox/" not in card.replace("product/inbox/goal/checkout-works", ""), card  # the null moved along
    assert f"{SHOP}/pain/checkout-fails:" in card
    assert _left(tmp_path) == [GOAL]
    assert w(tmp_path, "move", GOAL, "shop")[0] == cli.OK
    assert _left(tmp_path) == []
    assert w(tmp_path, "check") == (cli.OK, ["ok"])
    assert sorted(p.name for p in (tmp_path / "docs/kb/product/inbox").rglob("*.yml")) == ["area.yml", "removed.yml"]
    commit(tmp_path, "moved")
    assert ogy(tmp_path, "--rev", "HEAD", "check") == (cli.OK, ["ok"])


def test_a_null_address_that_would_land_on_an_entry_refuses_the_move(tmp_path: Path) -> None:
    _relayed(tmp_path)
    pain = {"address": f"{SHOP}/pain/checkout-fails", "says": "Buyers cannot pay."}
    assert w(tmp_path, "put", json.dumps(pain))[0] == cli.OK
    code, lines = w(tmp_path, "move", CARD, "shop")
    assert code == cli.REFUSED and "which exists" in lines[0], lines
