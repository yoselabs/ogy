"""The v3 put verb: validate and atomically save a candidate batch."""

from __future__ import annotations

from typing import Annotated
lazy from pathlib import Path

import any_yaml
import verbs
from pydantic import Field
from verb_cli import POSITIONAL

from ogy.adapters.command_output import Out, print_findings, read_batch
from ogy.adapters.verb_run import contain_batch, execute, locate
from ogy.check.similar import similar_decisions
from ogy.effective.links import Finding
from ogy.entries.model import literal_data, record_data
from ogy.entries.rules import Rule
from ogy.review.reopened import reopened_lines
from ogy.write.look_at_main import similar_on_main
from ogy.write.mutations import preview_losses
from ogy.write.transactions import preview_batch
from ogy.write.writer import save_batch
lazy from ogy.storage.snapshot import Snapshot
lazy from ogy.storage.storage import StorageBaseline

__all__ = ["NAME", "Put"]

NAME = "put"


def print_similar(before: Snapshot, after: Snapshot, out: Out) -> None:
    """For each decision the batch creates, the existing ones that ask or set alike; the agent says whether each is the same question."""
    for address in sorted(set(after.entries) - set(before.entries)):
        if after.entries[address].text("kind") != "decision":
            continue
        for other, why in similar_decisions(before, after.entries[address], address):
            out.write(f"similar to {address}: {other} ({why}); say whether it is the same question\n")


def preview_command(out: Out, snapshot: Snapshot, path: Path, *, root: Path | None = None, baseline: StorageBaseline | None = None) -> int:
    try:
        batch = read_batch(snapshot, path)
        if root is None:
            result = preview_batch(snapshot, batch)
        elif baseline is not None:
            result = save_batch(root, baseline, batch)
        else:
            out.write("saving requires a reader-issued storage baseline\n")
            return 3
    except (OSError, UnicodeError, ValueError, any_yaml.YAMLError) as error:
        finding = Finding(Rule.BATCH_SHAPE, "batch", str(error), occurrence=("input",), snapshot=snapshot.context)
        print_findings([finding], out)
        return 3
    print_findings(result.findings, out)
    if result.snapshot is None:
        return 3
    print_similar(snapshot, result.snapshot, out)
    out.write(similar_on_main(snapshot, result.snapshot))
    if root is not None:
        if not result.can_save:
            out.write("batch remains a preview; saving requires an inspected envelope\n")
            return 3
        out.write("candidate saved atomically\n")
        return 0
    out.write("preview valid; no files saved\n")
    for line in reopened_lines(snapshot, result.snapshot, result.members):
        out.write(line + "\n")
    losses = preview_losses(snapshot, result.snapshot, result.members)
    out.write("# candidate\n")
    out.write(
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


class Put:
    @verbs.write(destructive=True, idempotent=False, open_world=False)
    def put(
        self,
        directory: Annotated[Path, POSITIONAL, Field(description="the directory of entries to write")],
        *,
        file: Annotated[Path, Field(description="YAML or JSON batch file")],
        preview: Annotated[bool, Field(description="preview only; save no files")] = False,
    ) -> verbs.Outcome:
        """Validate and atomically save a candidate batch; with preview, validate it and save nothing."""
        target = verbs.shared()
        batch = contain_batch(target, directory, file)
        where = locate(target, directory)
        assert batch is not None  # noqa: S101 - a required argument

        def run(out: Out, snapshot: Snapshot, baseline: StorageBaseline | None) -> int:
            return preview_command(out, snapshot, batch, root=None if preview else where, baseline=baseline)

        return execute(target, where, run, baseline=True)
