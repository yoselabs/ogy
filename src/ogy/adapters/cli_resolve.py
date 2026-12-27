"""One resolve verb: without a file it shows the open choices of every clash and writes nothing; with one it settles them all."""

from __future__ import annotations

from typing import Annotated
lazy from pathlib import Path

import any_yaml
import verbs
from pydantic import Field
from verb_cli import POSITIONAL

from ogy.adapters.clash_report import settled
from ogy.adapters.clash_screens import asked
from ogy.adapters.clash_words import Telling
from ogy.adapters.command_output import Out, read_batch
from ogy.adapters.refusals import UsageRefusedError
from ogy.adapters.verb_run import contain_batch, execute, locate
from ogy.storage.git_reader import event_authors
from ogy.write.resolve import open_clash, resolve_clash
lazy from ogy.storage.snapshot import Snapshot
lazy from ogy.storage.storage import StorageBaseline

__all__ = ["NAME", "Resolve"]

NAME = "resolve"


def show(out: Out, snapshot: Snapshot, shown_as: str) -> int:
    try:
        clash = open_clash(snapshot)
    except ValueError as error:
        out.write(f"{error}\n")
        return 3
    if not clash.targets:
        out.write("nothing to resolve\n")
        return 0
    for line in asked(telling(snapshot), clash, shown_as):
        out.write(f"{line}\n")
    return 1


def telling(snapshot: Snapshot) -> Telling:
    root = snapshot.storage_root
    return Telling(snapshot, ({} if root is None else event_authors(root)) | snapshot.side_authors)


def settle(out: Out, snapshot: Snapshot, directory: Path, file: Path, name: str | None) -> int:
    try:
        request = read_batch(snapshot, file)
    except (OSError, UnicodeError, ValueError, any_yaml.YAMLError) as error:
        out.write(f"invalid choices file: {error}\n")
        return 3
    result, _, left = resolve_clash(directory, request, name=name, repository=snapshot.repository)
    if not result.can_save:
        # Every refusal here is the person's to settle: the text says how, so no policy line for an agent follows it.
        for finding in result.findings:
            out.write(f"{finding.text}\n")
        return 3
    if result.snapshot is not None:
        for line in settled(telling(snapshot), open_clash(snapshot), telling(result.snapshot), left):
            out.write(f"{line}\n")
    return 0


class Resolve:
    @verbs.write(destructive=True, idempotent=False, open_world=False)
    def resolve(
        self,
        directory: Annotated[Path, POSITIONAL, Field(description="the directory of entries to resolve in")],
        *,
        file: Annotated[
            Path | None,
            Field(description="YAML or JSON choices file: seen, by: owner, where, choices [{choice, option, said}]; without it, only read"),
        ] = None,
        name: Annotated[str | None, Field(description="name of the person who chose; default git user.name")] = None,
    ) -> verbs.Outcome:
        """Show every open choice of the base's clashes and their fingerprint; with a file of the owner's choices, settle them all."""
        shared = verbs.shared()
        if (shared.rev or ".") != ".":
            message = "only the working copy can be resolved"
            raise UsageRefusedError(message)
        where_to = locate(shared, directory)
        batch = contain_batch(shared, directory, file)

        def run(out: Out, snapshot: Snapshot, baseline: StorageBaseline | None) -> int:
            del baseline
            return show(out, snapshot, str(directory)) if batch is None else settle(out, snapshot, where_to, batch, name)

        # A file settles every clash at once, so the line that counts the ones just settled would be untrue.
        return execute(shared, where_to, run, clash_notice=batch is None)
