"""The v3 put verb: validate and atomically save a candidate batch."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING, cast

import any_yaml

from ogy.v3.git_reader import repository_root
from ogy.v3.links import Finding
from ogy.v3.model import Value, literal_data, record_data
from ogy.v3.mutations import preview_losses
from ogy.v3.rules import Rule
from ogy.v3.snapshot import require_contained
from ogy.v3.transactions import preview_batch
from ogy.v3.writer import save_batch

if TYPE_CHECKING:
    import argparse

    from ogy.v3.snapshot import Snapshot
    from ogy.v3.storage import StorageBaseline


NAME = "put"
BASELINE = True
HELP = "validate and atomically save a candidate batch"


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("directory", type=Path)
    parser.add_argument("--preview", action="store_true", help="preview only; save no files")
    parser.add_argument("--file", type=Path, required=True, help="YAML or JSON batch file")


def static(args: argparse.Namespace) -> str | None:
    del args
    return None


def normalize(args: argparse.Namespace) -> str | None:
    del args
    return None


def invoke(snapshot: Snapshot, args: argparse.Namespace, baseline: StorageBaseline | None = None) -> int:
    return preview_command(snapshot, args.file, root=None if args.preview else args.directory, baseline=baseline)


def preview_command(snapshot: Snapshot, path: Path, *, root: Path | None = None, baseline: StorageBaseline | None = None) -> int:
    try:
        if snapshot.repository is not None:
            require_contained(path, repository_root(snapshot.repository).resolve())
        # Plain values fit Value; the cast widens invariant mutable containers.
        batch = cast("Value", any_yaml.load_plain(path.read_text(encoding="utf-8")))
        if root is None:
            result = preview_batch(snapshot, batch)
        elif baseline is not None:
            result = save_batch(root, baseline, batch)
        else:
            sys.stdout.write("saving requires a reader-issued storage baseline\n")
            return 3
    except (OSError, UnicodeError, ValueError, any_yaml.YAMLError) as error:
        finding = Finding(Rule.BATCH_SHAPE, "batch", str(error), occurrence=("input",), snapshot=snapshot.context)
        sys.stdout.write(finding.line() + finding.details() + "\n")
        return 3
    for finding in result.findings:
        sys.stdout.write(finding.line() + finding.details() + "\n")
    if result.snapshot is None:
        return 3
    if root is not None:
        if not result.can_save:
            sys.stdout.write("batch remains a preview; saving requires an inspected envelope\n")
            return 3
        sys.stdout.write("candidate saved atomically\n")
        return 0
    sys.stdout.write("preview valid; no files saved\n")
    losses = preview_losses(snapshot, result.snapshot, result.members)
    sys.stdout.write("# candidate\n")
    sys.stdout.write(
        any_yaml.dump(
            literal_data(
                {
                    "base": {"format": result.snapshot.context.format, "constitution": result.snapshot.context.constitution},
                    "entries": {address: record_data(entry) for address, entry in sorted(result.snapshot.entries.items())},
                    **({"losses": losses} if losses else {}),
                }
            )
        )
    )
    return 0
