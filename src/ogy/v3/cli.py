"""V3 command dispatcher: shared options, snapshot loading, then one module per verb."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from ogy.v3 import cli_answer, cli_check, cli_find, cli_locks, cli_put, cli_review, cli_show, speaker
from ogy.v3.cli_check import check, explanation, plain_check
from ogy.v3.command_output import print_findings
from ogy.v3.git_reader import GitError, SnapshotUsageError, repository_root
from ogy.v3.links import Finding
from ogy.v3.readiness import unbuilt_checks
from ogy.v3.rules import Rule
from ogy.v3.snapshot import load
from ogy.v3.storage import read_baseline
from ogy.v3.storage_lock import BusyError

__all__ = ["check", "explanation", "plain_check", "run"]

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence


# The command table owns whether a verb operates on knowledge-base snapshots and is exposed over MCP.
COMMANDS = (
    (cli_check, True),
    (cli_show, True),
    (cli_put, True),
    (cli_review, True),
    (cli_find, True),
    (cli_answer, True),
    (cli_locks, False),
)
MODULES = {module.NAME: module for module, _ in COMMANDS}


def no_text(args: argparse.Namespace) -> None:
    del args


def hook(command: str, name: str) -> Callable[[argparse.Namespace], str | None]:
    """A verb's optional `normalize` (its usage error) or `static` (text that needs no snapshot); a verb with none answers `None`."""
    return getattr(MODULES[command], name, no_text)


def parser(*, repository: bool = False, mcp: bool = False) -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="ogy3", description="V3 requirements checker and candidate writer", allow_abbrev=False)
    root.add_argument("--repo", type=Path, help="discover from this directory (symlinks resolved); default: current directory")
    if repository:
        root.add_argument("--rev", default=".", help="read this repository revision; default: working copy (.)")
    commands = root.add_subparsers(dest="command", required=True)
    for module, snapshot_command in COMMANDS:
        if mcp and not snapshot_command:
            continue
        command = commands.add_parser(module.NAME, help=module.HELP, allow_abbrev=False)
        module.configure(command)
        command.set_defaults(verb_parser=command)
        if getattr(module, "RECORDS_ANSWERS", False):
            cli_answer.configure_speaker(command)
        if not snapshot_command:
            continue
        command.add_argument("--repo", type=Path, default=argparse.SUPPRESS, help="discover from this directory (symlinks resolved)")
        command.add_argument(
            "--rev", default=argparse.SUPPRESS if repository else ".", help="read this repository revision; default: working copy (.)"
        )
    return root


def refused(args: argparse.Namespace, code: int) -> int:
    """A run that could not load a snapshot still says which checks `check --ready` never built."""
    if args.command == "check" and args.ready:
        sys.stdout.write(unbuilt_checks())
    return code


def run(argv: Sequence[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    options = argv[: argv.index("--")] if "--" in argv else argv
    root = parser(repository=any(arg == "--repo" or arg.startswith("--repo=") for arg in options))
    args = root.parse_args(argv)
    args.explicit_snapshot = any(arg in {"--repo", "--rev"} or arg.startswith(("--repo=", "--rev=")) for arg in options)
    hint = speaker.hint(args.by) if getattr(MODULES[args.command], "RECORDS_ANSWERS", False) else ""
    if usage := hook(args.command, "normalize")(args):
        args.verb_parser.error(usage)
    if (text := hook(args.command, "static")(args)) is not None:
        sys.stdout.write(text)
        return 0
    try:
        if args.command == cli_locks.NAME:
            return cli_locks.invoke(None, args)
        repository = None
        if args.repo is not None:
            repository = args.repo.resolve(strict=True)
            repository_root(repository)
        baseline = (
            read_baseline(args.directory, revision=args.rev, repository=repository, bootstrap=True)
            if MODULES[args.command].BASELINE
            else None
        )
        snapshot = baseline.snapshot if baseline is not None else load(args.directory, revision=args.rev, repository=repository)
    except (OSError, ValueError, GitError, SnapshotUsageError) as error:
        usage = isinstance(error, SnapshotUsageError)
        sys.stdout.write(f"{error}\n" if usage or isinstance(error, BusyError) else f"repository unavailable: {args.repo}: {error}\n")
        return refused(args, 2 if usage else 3)
    sys.stdout.write("".join(notice + "\n" for notice in snapshot.recovery_notices))
    if snapshot.errors:
        findings = (
            Finding(Rule.LOAD_ERROR, e.subject, e.text, field_path=e.field_path, snapshot=snapshot.context) for e in snapshot.errors
        )
        print_findings(findings, corrupt=True)
        return refused(args, 3)
    sys.stdout.write(snapshot.context.header())
    if snapshot.forks:
        sys.stdout.write(f"{len(snapshot.forks)} history forks: see check\n")
    code = MODULES[args.command].invoke(snapshot, args, baseline)
    if code == 0:
        sys.stdout.write(hint)
    return code


def main() -> None:
    raise SystemExit(run())
