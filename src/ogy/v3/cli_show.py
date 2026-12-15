"""The v3 show verb: one entry, or a builder view (context, schema, impact, snapshot difference)."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

import any_yaml

from ogy.v3 import show_views
from ogy.v3.model import literal_data, record_data
from ogy.v3.snapshot import load

if TYPE_CHECKING:
    import argparse

    from ogy.v3.snapshot import Snapshot
    from ogy.v3.storage import StorageBaseline

NAME = "show"
BASELINE = False
HELP = "print one v3 entry, or a builder view of the snapshot"
VIEWS = ("entry", "context", "schema", "impact", "diff")


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("address", metavar="address|kind|directory", nargs="?", help="entry, impact and schema target; see --view")
    parser.add_argument("directory", type=Path, nargs="?")
    parser.add_argument(
        "--view",
        choices=VIEWS,
        default="entry",
        help="entry: print one entry; context: constitution, glossary and work counts (target: directory); "
        "schema: generated schema of one kind or of all; impact: reasons and reverse impact of an entry; "
        "diff: entries added, removed or changed since --against (target: directory)",
    )
    parser.add_argument("--against", metavar="revision", help="with --view diff: the earlier revision to compare with")


def normalize(args: argparse.Namespace) -> str | None:
    """Usage errors for the view's arguments; a directory-only view takes it in the first position."""
    view = args.view
    if (view == "diff") != (args.against is not None):
        return "--against belongs to --view diff, which needs it"
    if view in {"context", "diff"}:
        if args.address is not None and args.directory is not None:
            return f"--view {view} takes a directory only"
        args.directory, args.address = Path(args.address) if args.address is not None else args.directory, None
    elif view in {"entry", "impact"} and args.address is None:
        return f"--view {view} needs an address"
    args.directory = args.directory if args.directory is not None else Path()
    return None


def invoke(snapshot: Snapshot, args: argparse.Namespace, baseline: StorageBaseline | None = None) -> int:
    del baseline
    view = args.view
    if view == "context":
        sys.stdout.write(show_views.context_view(snapshot))
        return 0
    if view == "diff":
        earlier = load(args.directory, revision=args.against, repository=snapshot.repository)
        if earlier.errors:
            sys.stdout.write("".join(f"{error.subject}: {error.text}\n" for error in earlier.errors))
            return 3
        sys.stdout.write(f"# since: {args.against}\n" + show_views.diff_view(earlier, snapshot))
        return 0
    text = (
        show_views.schema_view(args.address)
        if view == "schema"
        else show_views.impact_view(snapshot, args.address)
        if view == "impact"
        else None
    )
    if view == "entry":
        entry = snapshot.entries.get(args.address)
        text = any_yaml.dump(literal_data(record_data(entry))) if entry else None
    if text is None:
        sys.stdout.write(f"not found: {args.address}\n")
        return 4
    sys.stdout.write(text)
    return 0
