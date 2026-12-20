"""The v3 find verb: words or stable ids across live and removed entries and answers."""

from __future__ import annotations

from typing import Annotated
lazy from pathlib import Path

import verbs
from pydantic import Field
from verb_cli import POSITIONAL

from ogy import find
from ogy.refusals import UsageRefusedError
from ogy.verb_run import execute, locate
lazy from ogy.command_output import Out
lazy from ogy.snapshot import Snapshot
lazy from ogy.storage import StorageBaseline

__all__ = ["NAME", "Find"]

NAME = "find"


class Find:
    @verbs.read(open_world=False)
    def find(
        self,
        directory: Annotated[Path, POSITIONAL, Field(description="the directory of entries to search")],
        words: Annotated[
            list[str], POSITIONAL, Field(description="every word must occur (any case) in the entry's text or address, or in the answer")
        ],
    ) -> verbs.Outcome:
        """Search words or stable ids across live and removed entries and recorded answers."""
        if not words:
            message = "'words' needs at least one value"
            raise UsageRefusedError(message)
        if not all(word.strip() for word in words):
            message = "find words must be non-empty"
            raise UsageRefusedError(message)
        target = verbs.shared()

        def run(out: Out, snapshot: Snapshot, baseline: StorageBaseline | None) -> int:
            del baseline
            out.write(find.render(find.search(snapshot, tuple(words))))
            return 0

        return execute(target, locate(target, directory), run)
