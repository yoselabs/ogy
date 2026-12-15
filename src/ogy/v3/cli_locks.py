"""Account lock maintenance, independent of any base or repository snapshot."""

from __future__ import annotations

import math
import sys
from typing import TYPE_CHECKING

from ogy.v3.storage_lock import DEFAULT_PRUNE_AGE_SECONDS, prune

if TYPE_CHECKING:
    import argparse

    from ogy.v3.snapshot import Snapshot
    from ogy.v3.storage import StorageBaseline

NAME = "locks"
BASELINE = False
HELP = "prune old unheld account lock metadata (stop older ogy binaries first)"


def configure(parser: argparse.ArgumentParser) -> None:
    parser.description = "Prune old unheld account lock metadata. Stop older ogy binaries before the first prune."
    parser.add_argument("operation", choices=["prune"])
    parser.add_argument(
        "--older-than",
        type=float,
        default=DEFAULT_PRUNE_AGE_SECONDS,
        metavar="SECONDS",
        help=f"minimum file age; default: {DEFAULT_PRUNE_AGE_SECONDS:g} seconds; 0 includes freshly used files",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="preserve metadata; briefly takes exclusive locks and can transiently cause busy results",
    )


def normalize(args: argparse.Namespace) -> str | None:
    if args.repo is not None or args.explicit_snapshot:
        return "locks operates on the account namespace; --repo and --rev do not apply"
    if not math.isfinite(args.older_than) or args.older_than < 0:
        return "--older-than must be finite and nonnegative"
    return None


def static(args: argparse.Namespace) -> str | None:
    del args
    return None


def invoke(snapshot: Snapshot | None, args: argparse.Namespace, baseline: StorageBaseline | None = None) -> int:
    del snapshot, baseline
    result = prune(min_age_seconds=args.older_than, dry_run=args.dry_run)
    mode = "dry run" if args.dry_run else "prune"
    sys.stdout.write(
        f"locks {mode}: scanned {result.scanned}, eligible {result.eligible}, removed {result.removed}, "
        f"busy {result.busy}, fresh {result.fresh}, changed {result.changed}\n"
    )
    return 0
