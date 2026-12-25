"""The v3 command line and tool list: one app of the verbs in `ogy.cli_*`, read by the CLI here and by the MCP adapter."""

from __future__ import annotations

import asyncio
import sys
from typing import TYPE_CHECKING

import verbs

from ogy.adapters.cli_answer import Answer
from ogy.adapters.cli_check import Check
from ogy.adapters.cli_find import Find
from ogy.adapters.cli_locks import Locks
from ogy.adapters.cli_put import Put
from ogy.adapters.cli_resolve import Resolve
from ogy.adapters.cli_review import Review
from ogy.adapters.cli_show import Show
from ogy.adapters.verb_run import Target

if TYPE_CHECKING:
    from collections.abc import Sequence

    from verbs._cli import Cli

__all__ = ["DESCRIPTION", "app", "build", "main", "run"]

DESCRIPTION = "V3 requirements checker and candidate writer"


def app() -> verbs.App:
    """The verbs, declared once: `locks` is the only one the CLI alone has."""
    declared = verbs.App("ogy", version="3", instructions=DESCRIPTION)
    for owner in (Check(), Show(), Put(), Review(), Find(), Answer(), Resolve(), Locks()):
        declared.include(owner, group=None)
    return declared


def build() -> Cli:
    """The command line: `--repo` and `--rev` stand before or after the command."""
    return app().build_cli(shared=Target, description=DESCRIPTION)


def run(argv: Sequence[str] | None = None) -> int:
    """Run one command line and answer its exit code: the composition root of a sync caller."""
    return asyncio.run(build().run(list(sys.argv[1:] if argv is None else argv), prog="ogy"))


def main() -> None:
    raise SystemExit(run())
