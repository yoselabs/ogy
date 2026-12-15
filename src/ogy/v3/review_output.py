"""One public review rendering shared by review and focused YAML show."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.review_cards import review_cards
from ogy.v3.review_history import recorded_choices, related_decisions

if TYPE_CHECKING:
    from ogy.v3.model import Value
    from ogy.v3.review_display import ReviewDisplay
    from ogy.v3.snapshot import Snapshot


def render_review(display: ReviewDisplay) -> str:
    return display.render() + f"Display fingerprint: {display.fingerprint}\n"


def show_review(snapshot: Snapshot, address: str) -> dict[str, Value]:
    decisions = related_decisions(snapshot, address)
    if not decisions:
        return {}
    return {
        "history": recorded_choices(snapshot, decisions),
        "review": [*render_review(review_cards(snapshot, decisions)).removesuffix("\n").split("\n")],
    }
