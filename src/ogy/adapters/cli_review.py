"""Read-only review of explicit ordered cards or current unanswered and reopened meanings."""

from __future__ import annotations

from typing import Annotated, cast
lazy from pathlib import Path

import verbs
from pydantic import Field
from verb_cli import MANY, POSITIONAL

from ogy.adapters.refusals import UsageRefusedError
from ogy.adapters.verb_run import execute, locate
from ogy.events.history_events import require
from ogy.review.impact import open_rows
from ogy.review.impact_words import to_confirm
from ogy.review.review_cards import review_cards
from ogy.review.review_history import review_base, review_selection
from ogy.review.review_output import render_review
lazy from ogy.adapters.command_output import Out
lazy from ogy.entries.values import Value
lazy from ogy.storage.base_documents import parse_value
lazy from ogy.storage.snapshot import Snapshot
lazy from ogy.storage.storage import StorageBaseline

__all__ = ["NAME", "Review"]

NAME = "review"


def review(out: Out, snapshot: Snapshot, shown: Snapshot, cards: list[str] | None, *, everything: bool, fills: str | None) -> int:
    addresses = cards
    rows: dict[str, str] = {}
    if addresses is None and everything:
        addresses = sorted(address for address, entry in snapshot.entries.items() if entry.text("kind") == "decision")
    elif addresses is None:
        base = review_base(snapshot)
        addresses = review_selection(snapshot, base)
        rows = open_rows(snapshot, base, addresses)
    if rows:  # said above the cards, outside what the display fingerprint covers
        out.write("\n".join([*to_confirm(snapshot, rows), f"  each card: ogy review --cards {' '.join(rows)}"]) + "\n")
    if not addresses:
        if rows:
            return 0
        out.write("No questions awaiting review.\n")
        return 0
    try:
        supplied = parse_value(fills) if fills is not None else {}
        require(
            isinstance(supplied, dict) and all(isinstance(key, str) and isinstance(value, dict) for key, value in supplied.items()),
            "review fills must map decisions to fill-name mappings",
        )
        display = review_cards(snapshot, addresses, fills=cast("dict[str, dict[str, Value]]", supplied))
        rendered = render_review(display)
    except ValueError as error:
        out.write(f"invalid review: {error}\n")
        return 2
    out.write(rendered.removeprefix(shown.context.header()))
    return 0


class Review:
    @verbs.read(open_world=False)
    def review(
        self,
        directory: Annotated[
            Path | None, POSITIONAL, Field(description="the directory of entries to review; default: current directory")
        ] = None,
        *,
        cards: Annotated[list[str] | None, MANY, Field(description="review exactly these cards (decision/id), in this order")] = None,
        all_: Annotated[bool, Field(alias="all", description="include settled questions")] = False,
        fills: Annotated[
            str | None, Field(description="YAML/JSON decision-to-fill-name mappings; review the bound values before answering")
        ] = None,
    ) -> verbs.Outcome:
        """Display unanswered or reopened questions and their fingerprint; store nothing."""
        if cards is not None and not cards:
            message = "'cards' needs at least one value"
            raise UsageRefusedError(message)
        if cards is not None and all_:
            message = "--all: not allowed with --cards"
            raise UsageRefusedError(message)
        target = verbs.shared()

        def run(out: Out, snapshot: Snapshot, baseline: StorageBaseline | None) -> int:
            del baseline
            with snapshot.trusted_index() as indexed:  # review only reads: every projection indexes just what it changes
                return review(out, indexed, snapshot, cards, everything=all_, fills=fills)

        return execute(target, locate(target, directory), run)
