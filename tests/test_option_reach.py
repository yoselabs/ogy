"""Decision product/review/decision/removal-cost-on-card, answered whole-reach: under each option the review card prints how many
entries read what the option rewords, and once per decision how many other decisions cite it with `because`; a zero prints nothing."""

import json
lazy from pathlib import Path

from tests.v1_fixtures import REASON, write

DECISION = "product/app/decision/fee"
CITING = "product/app/decision/fee-notice"
FEE = "product/app/quantity/fee"
LINKER = "product/app/workflow/borrow/step/ask/timeout"


def w(repo: Path, *argv: str) -> tuple[int, list[str]]:
    return write(repo, "--rev", ".", *argv)


def _fee(repo: Path, *, rewords: bool = True) -> None:
    options = {
        "keep": {
            "label": "Keep the fee",
            "decided": "The fee stays.",
            "sets": {FEE: {"says": "The fee.", "is": 2, "unit": "EUR"}} if rewords else {},
        },
        "raise": {
            "label": "Raise the fee",
            "decided": "The fee goes up.",
            "sets": {FEE: {"says": "The fee.", "is": 3, "unit": "EUR"}} if rewords else {},
        },
    }
    record = {
        "address": DECISION,
        "because": [REASON],
        "question": "Is there a fee?",
        "options": options,
        "proposal": {"chose": "keep", "why": "Loans cost."},
    }
    code, lines = w(repo, "put", json.dumps(record))
    assert code == 0, lines


def _card(repo: Path) -> str:
    return "\n".join(w(repo, "review")[1])


def test_an_option_that_rewords_a_read_entry_prints_the_reads_line(repo: Path) -> None:
    _fee(repo)
    card = _card(repo)
    assert f"      reads: 1 entry reads what this rewords: {LINKER}" in card, card
    assert card.count("reads:") == 2  # one under each option


def test_a_decision_cited_by_because_prints_the_rests_line(repo: Path) -> None:
    _fee(repo)
    record = {
        "address": CITING,
        "because": [DECISION],
        "question": "Is the fee shown?",
        "options": {"yes": {"label": "Shown", "decided": "The fee is shown.", "sets": {}}},
        "proposal": {"chose": "yes", "why": "Clear."},
    }
    code, lines = w(repo, "put", json.dumps(record))
    assert code == 0, lines
    card = _card(repo)
    assert f"   rests on this: 1 decision cites it with because: {CITING}" in card, card


def test_zero_counts_print_nothing(repo: Path) -> None:
    _fee(repo, rewords=False)  # nothing is reworded, and nothing cites the decision
    card = _card(repo)
    assert "rests on this" not in card
    assert "reads:" not in card
