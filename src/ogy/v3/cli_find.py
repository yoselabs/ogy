"""The v3 find verb: words or stable ids across live and removed entries and answers."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from ogy.v3 import find

if TYPE_CHECKING:
    import argparse

    from ogy.v3.snapshot import Snapshot
    from ogy.v3.storage import StorageBaseline

NAME = "find"
BASELINE = False
HELP = "search words or stable ids across live and removed entries and recorded answers"


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("directory", type=Path)
    parser.add_argument("words", nargs="+", help="every word must occur (any case) in the entry's text or address, or in the answer")


def normalize(args: argparse.Namespace) -> str | None:
    return None if all(word.strip() for word in args.words) else "find words must be non-empty"


def static(args: argparse.Namespace) -> str | None:
    del args
    return None


def invoke(snapshot: Snapshot, args: argparse.Namespace, baseline: StorageBaseline | None = None) -> int:
    del baseline
    sys.stdout.write(find.render(find.search(snapshot, tuple(args.words))))
    return 0
