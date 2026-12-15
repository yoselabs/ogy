"""The v3 show verb: one entry, or a builder view (context, schema, impact, snapshot difference)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import any_yaml

from ogy.v3 import show_readback, show_views
from ogy.v3.fingerprints import fingerprint
from ogy.v3.git_reader import GitError, SnapshotUsageError
from ogy.v3.model import KINDS, literal_data, record_data
from ogy.v3.review_output import show_review
from ogy.v3.snapshot import load

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ogy.v3.snapshot import Snapshot
    from ogy.v3.storage import StorageBaseline

NAME = "show"
BASELINE = False
HELP = "print one v3 entry, or a builder view of the snapshot"
VIEWS = ("entry", "context", "schema", "impact", "diff", "readback")


class Once(argparse.Action):
    """A store option that may be given once: a repeat is a usage error of this verb (exit 2), never a silent last-wins."""

    def __call__(
        self,
        parser: argparse.ArgumentParser,
        namespace: argparse.Namespace,
        values: str | Sequence[object] | None,
        option_string: str | None = None,
    ) -> None:
        given = namespace.__dict__.setdefault("given_once", set())
        if self.dest in given:
            parser.error(f"{option_string} was given twice")
        given.add(self.dest)
        setattr(namespace, self.dest, values)


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("address", metavar="address|kind|directory", nargs="?", help="entry, impact and schema target; see --view")
    parser.add_argument("directory", type=Path, nargs="?")
    parser.add_argument(
        "--view",
        choices=VIEWS,
        default="entry",
        action=Once,
        help="entry: print one entry; context: constitution, glossary and work counts (target: directory); "
        "schema: generated schema of one kind or `all`; impact: reasons and reverse impact of an entry; "
        "diff: entries and answers added, removed or changed since --against (target: directory); "
        "readback: every recorded answer with its paraphrase, speaker, delegation and note (target: directory)",
    )
    parser.add_argument("--where", action=Once, metavar="session", help="with --view readback: only answers recorded in this session text")
    parser.add_argument("--against", action=Once, metavar="revision", help="with --view diff: the earlier revision to compare with")


def static(args: argparse.Namespace) -> str | None:
    """The schema is generated from the tables, so it needs no snapshot; an explicit --repo or --rev still loads one."""
    explicit = args.explicit_snapshot
    return show_views.schema_view(args.address) if args.view == "schema" and not explicit else None


def option_usage(args: argparse.Namespace) -> str | None:
    """`--against` belongs to diff and `--where` to readback; each needs a non-empty value."""
    if (args.view == "diff") != (args.against is not None) or args.against == "":
        return "--against belongs to --view diff, which needs a revision"
    if args.where is not None and (args.view != "readback" or args.where == ""):
        return "--where belongs to --view readback and needs a session text"
    return None


def normalize(args: argparse.Namespace) -> str | None:
    """Usage errors for the view's arguments; a directory-only view takes it in the first position."""
    view = args.view
    if usage := option_usage(args):
        return usage
    if args.address == "" and view in {"entry", "impact", "schema"}:
        return f"--view {view} needs a non-empty selection"
    if view in {"context", "diff", "readback"}:
        if args.address is not None and args.directory is not None:
            return f"--view {view} takes a directory only"
        args.directory, args.address = Path(args.address) if args.address is not None else args.directory, None
    elif args.address is None:
        return f"--view {view} needs {'a kind or all' if view == 'schema' else 'an address'}"
    elif view == "schema" and args.address != "all" and args.address not in KINDS:
        return f"unknown kind {args.address}; use one of {', '.join(KINDS)} or all"
    args.directory = args.directory if args.directory is not None else Path()
    return None


def diff_command(snapshot: Snapshot, args: argparse.Namespace) -> int:
    try:
        earlier = load(args.directory, revision=args.against, repository=snapshot.repository)
    except SnapshotUsageError as error:
        sys.stdout.write(f"{error}\n")
        return 2
    except (OSError, ValueError, GitError) as error:
        sys.stdout.write(f"revision unavailable: {args.against}: {error}\n")
        return 3
    if earlier.errors:
        sys.stdout.write("".join(f"{error.subject}: {error.text}\n" for error in earlier.errors))
        return 3
    sys.stdout.write(f"# since: {earlier.context.revision}\n" + show_views.diff_view(earlier, snapshot))
    return 0


def render(snapshot: Snapshot, args: argparse.Namespace) -> str | None:
    match args.view:
        case "context":
            return show_views.context_view(snapshot)
        case "impact":
            return show_views.impact_view(snapshot, args.address)
        case "readback":
            return show_readback.readback_view(snapshot, args.where)
        case "schema":
            return show_views.schema_view(args.address)
    entry = snapshot.entries.get(args.address)
    if entry is None:
        return None
    return f"Entry fingerprint: {fingerprint(record_data(entry))}\n" + any_yaml.dump(
        literal_data({**record_data(entry), **show_review(snapshot, args.address)})
    )


def invoke(snapshot: Snapshot, args: argparse.Namespace, baseline: StorageBaseline | None = None) -> int:
    del baseline
    if args.view == "diff":
        return diff_command(snapshot, args)
    text = render(snapshot, args)
    sys.stdout.write(f"not found: {args.address}\n" if text is None else text)
    return 4 if text is None else 0
