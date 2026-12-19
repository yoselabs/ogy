"""The v3 put verb: validate and atomically save a candidate batch."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

import any_yaml

from ogy.command_output import print_findings, read_batch
from ogy.links import Finding
from ogy.model import literal_data, record_data
from ogy.mutations import preview_losses
from ogy.rules import Rule
from ogy.similar import similar_decisions
from ogy.transactions import preview_batch
from ogy.writer import save_batch

if TYPE_CHECKING:
    import argparse

    from ogy.snapshot import Snapshot
    from ogy.storage import StorageBaseline


NAME = "put"
BASELINE = True
HELP = "validate and atomically save a candidate batch"


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("directory", type=Path)
    parser.add_argument("--preview", action="store_true", help="preview only; save no files")
    parser.add_argument("--file", type=Path, required=True, help="YAML or JSON batch file")


def invoke(snapshot: Snapshot, args: argparse.Namespace, baseline: StorageBaseline | None = None) -> int:
    return preview_command(snapshot, args.file, root=None if args.preview else args.directory, baseline=baseline)


def print_similar(before: Snapshot, after: Snapshot) -> None:
    """For each decision the batch creates, the existing ones that ask or set alike; the agent says whether each is the same question."""
    for address in sorted(set(after.entries) - set(before.entries)):
        if after.entries[address].text("kind") != "decision":
            continue
        for other, why in similar_decisions(before, after.entries[address], address):
            sys.stdout.write(f"similar to {address}: {other} ({why}); say whether it is the same question\n")


def preview_command(snapshot: Snapshot, path: Path, *, root: Path | None = None, baseline: StorageBaseline | None = None) -> int:
    try:
        batch = read_batch(snapshot, path)
        if root is None:
            result = preview_batch(snapshot, batch)
        elif baseline is not None:
            result = save_batch(root, baseline, batch)
        else:
            sys.stdout.write("saving requires a reader-issued storage baseline\n")
            return 3
    except (OSError, UnicodeError, ValueError, any_yaml.YAMLError) as error:
        finding = Finding(Rule.BATCH_SHAPE, "batch", str(error), occurrence=("input",), snapshot=snapshot.context)
        print_findings([finding])
        return 3
    print_findings(result.findings)
    if result.snapshot is None:
        return 3
    print_similar(snapshot, result.snapshot)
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
