"""The `stamp` command's arguments, kept out of `ogy.cli` (decisions software/ontology/decision/built-line-writer and
stamping-across-languages): one verb with two modes, a test report and a statement."""

import argparse
from collections.abc import Callable

type Verb = Callable[..., argparse.ArgumentParser]  # `cli._verb`, which also adds the global flags

__all__ = ["add"]


def add(verb: Verb, commands: object, where: str, at: str) -> None:
    stamping = verb(
        commands,
        "stamp",
        "write built lines from a test report, or state that a change was built",
        "With --report <file>: the file is JUnit XML, which pytest (--junitxml), vitest, jest and cargo nextest write, and no runner "
        "is run. Every entry whose proofs all passed gets its built line; one whose proof failed loses its line; a skipped or missing "
        "one is left. A changed entry is written only when its own test or place moved with it, else it waits for a statement; a "
        "report that names no test a proof names, or a skip with no reason, is refused and writes nothing. With an address: a "
        "statement (--seen the hash the report printed, --did or --nothing with your words, --where who says so): the line is "
        "written as the entry is now, marked as a statement, and `ogy dropped` lists it to the owner. A statement clears a change "
        "only, never an unbuilt entry, a recheck or a code change.",
    )
    stamping.add_argument("address", nargs="?", help="the entry to state a change of (a statement); without it, give --report")
    stamping.add_argument("--report", help="a JUnit XML test report, a file inside the repository (a run of `just stamp` writes one)")
    stamping.add_argument(
        "--confirm",
        metavar="ADDRESS",
        help="the one way to clear a code change, a gone or several-places citation named by hand: re-read the entry's src, write fresh "
        "code receipts of it alone, print each old -> new and who confirmed (needs --seen and --where)",
    )
    stamping.add_argument(
        "--seen",
        help="a statement: the entry's hash as the report run printed it; a --confirm: the token `ogy work` printed in the row "
        "(a digest of the code receipts, stale after a code edit)",
    )
    stamping.add_argument("--did", help="a statement: what was changed to build it (an entry built by what reads it, or a reason)")
    stamping.add_argument("--nothing", help="a statement: why nothing needed to change")
    stamping.add_argument("--where", help=where)
    stamping.add_argument("--at", help=at)
    stamping.add_argument("--via", help="a statement on a carried entry: the entry that builds it; its test or place must have moved")
