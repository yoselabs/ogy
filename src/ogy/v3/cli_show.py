"""The v3 show verb: print one entry."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

import any_yaml

from ogy.v3.model import literal_data, record_data
from ogy.v3.review_output import show_review

if TYPE_CHECKING:
    import argparse

    from ogy.v3.snapshot import Snapshot
    from ogy.v3.storage import StorageBaseline


NAME = "show"
BASELINE = False
HELP = "print one v3 entry"


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("address", metavar="kind/id")
    parser.add_argument("directory", type=Path, nargs="?", default=Path())


def invoke(snapshot: Snapshot, args: argparse.Namespace, baseline: StorageBaseline | None = None) -> int:
    del baseline
    entry = snapshot.entries.get(args.address)
    if entry is None:
        sys.stdout.write(f"not found: {args.address}\n")
        return 4
    sys.stdout.write(any_yaml.dump(literal_data({**record_data(entry), **show_review(snapshot, args.address)})))
    return 0
