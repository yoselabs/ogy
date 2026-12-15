"""Decision product/review/decision/removal-cost-on-card: an option that sets an entry to null shows, on the review card, under
the put and on the board, how many entries link to it and which; after the answer they are its said-no work."""

import json
lazy from pathlib import Path

from starlette.testclient import TestClient
from tests.v1_fixtures import REASON, write

from ogy import ops
from ogy.receipts import Status
from ogy.target import Target
from ogy.web.serve import application

DECISION = "product/app/decision/fee"
FEE = "product/app/quantity/fee"
LINKER = "product/app/workflow/borrow/step/ask/timeout"


def w(repo: Path, *argv: str) -> tuple[int, list[str]]:
    return write(repo, "--rev", ".", *argv)


def _decision(repo: Path) -> list[str]:
    record = {
        "address": DECISION,
        "because": [REASON],
        "question": "Is there a fee?",
        "options": {
            "keep": {"label": "Keep the fee", "decided": "The fee stays.", "sets": {FEE: {"is": 2}}},
            "drop": {"label": "No fee", "decided": "There is no fee.", "sets": {FEE: None}},
        },
        "proposal": {"chose": "keep", "why": "Loans cost."},
    }
    code, lines = w(repo, "put", json.dumps(record))
    assert code == 0, lines
    return lines


def test_the_put_and_the_card_show_what_links_to_a_removed_entry(repo: Path) -> None:
    put = _decision(repo)
    assert f"  removes (option drop): {FEE}: 1 entry links to it: {LINKER}" in put, put
    card = w(repo, "review")[1]
    assert f"{FEE} does not exist; 1 entry links to it: {LINKER}" in "\n".join(card), card


def test_the_cost_is_the_said_no_work_after_the_answer(repo: Path) -> None:
    _decision(repo)
    target = Target(repo)
    ops.run_answer(target, DECISION, "drop", "No fee", "ai:claude/1")
    work = [item.address for item in ops.run_work(target).value if item.status == Status.SAID_NO]
    assert work == [LINKER]


def test_the_board_carries_the_cost_per_option(repo: Path) -> None:
    target = Target(repo)
    _decision(repo)
    with TestClient(application(target), base_url="http://127.0.0.1:8123") as client:
        options = client.get("/api/standing").json()["decisions"][DECISION]["options"]
    assert options[f"{DECISION}/option/drop"]["removes"] == {FEE: [LINKER]}
    assert options[f"{DECISION}/option/keep"]["removes"] == {}
