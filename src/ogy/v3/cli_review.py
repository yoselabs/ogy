"""Read-only review of explicit ordered cards or current unanswered and reopened meanings."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING, cast

import any_yaml

from ogy.v3.history_events import require
from ogy.v3.review_cards import review_cards
from ogy.v3.review_history import review_selection
from ogy.v3.review_output import render_review
lazy from ogy.v3.model import Value

if TYPE_CHECKING:
    import argparse

    from ogy.v3.snapshot import Snapshot
    from ogy.v3.storage import StorageBaseline

NAME = "review"
BASELINE = False
HELP = "display unanswered or reopened questions and their fingerprint; store nothing"


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("directory", type=Path, nargs="?", default=Path())
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--cards", nargs="+", metavar="decision/id", help="review exactly these cards, in this order")
    selection.add_argument("--all", action="store_true", help="include settled questions")
    parser.add_argument("--fills", help="YAML/JSON decision-to-fill-name mappings; review the bound values before answering")


def static(args: argparse.Namespace) -> str | None:
    del args
    return None


def normalize(args: argparse.Namespace) -> str | None:
    del args
    return None


def invoke(snapshot: Snapshot, args: argparse.Namespace, baseline: StorageBaseline | None = None) -> int:
    del baseline
    addresses = args.cards
    if addresses is None:
        addresses = (
            sorted(address for address, entry in snapshot.entries.items() if entry.text("kind") == "decision")
            if args.all
            else review_selection(snapshot)
        )
    if not addresses:
        sys.stdout.write("No questions awaiting review.\n")
        return 0
    try:
        supplied = any_yaml.load_plain(args.fills) if args.fills is not None else {}
        require(
            isinstance(supplied, dict) and all(isinstance(key, str) and isinstance(value, dict) for key, value in supplied.items()),
            "review fills must map decisions to fill-name mappings",
        )
        display = review_cards(snapshot, addresses, fills=cast("dict[str, dict[str, Value]]", supplied))
        rendered = render_review(display)
    except (ValueError, any_yaml.YAMLError) as error:
        sys.stdout.write(f"invalid review: {error}\n")
        return 2
    sys.stdout.write(rendered.removeprefix(snapshot.context.header()))
    return 0
