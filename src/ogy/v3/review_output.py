"""One public review rendering shared by review and focused YAML show."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.forks import fork_lines, implicated
from ogy.v3.records import record_data
from ogy.v3.review_cards import review_cards
from ogy.v3.review_history import recorded_choices, related_decisions

if TYPE_CHECKING:
    from ogy.v3.model import Value
    from ogy.v3.review_display import ReviewDisplay
    from ogy.v3.snapshot import Snapshot


def render_review(display: ReviewDisplay) -> str:
    receipt = f"Display fingerprint: {display.fingerprint}" if display.history_backed else "Answer receipts unavailable: untrusted base."
    return display.render() + receipt + "\n"


def show_review(snapshot: Snapshot, address: str) -> dict[str, Value]:
    decisions = related_decisions(snapshot, address)
    conflict: dict[str, Value] = (
        {
            "state": "unanswered [history fork]",
            "forks": list(fork_lines(snapshot)),
            "competing": {key: record_data(snapshot.history.events[key]) for key in sorted(implicated(snapshot)[1])},
        }
        if address in implicated(snapshot)[0]
        else {}
    )
    if not decisions:
        return conflict
    return {
        **conflict,
        "history": recorded_choices(snapshot, decisions),
        "review": [*render_review(review_cards(snapshot, decisions)).removesuffix("\n").split("\n")],
    }
