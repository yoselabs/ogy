"""V3 command dispatcher: shared options, snapshot loading, then one module per verb."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from ogy.v3 import cli_check, cli_put, cli_show
from ogy.v3.cli_check import check, explanation, plain_check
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

    from ogy.v3.snapshot import Snapshot
    from ogy.v3.storage import StorageBaseline

MODULES = {"check": cli_check, "show": cli_show, "put": cli_put}
VERBS: dict[str, Callable[[Snapshot, argparse.Namespace, StorageBaseline | None], int]] = {
    "check": cli_check.check_command,
    "show": cli_show.show_command,
    "put": cli_put.put_command,
}
BASELINE_VERBS = frozenset({"put"})


def parser(*, repository: bool = False) -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="ogy3", description="V3 requirements checker and candidate writer", allow_abbrev=False)
    root.add_argument("--repo", type=Path, help="discover from this directory (symlinks resolved); default: current directory")
    if repository:
        root.add_argument("--rev", default=".", help="read this repository revision; default: working copy (.)")
    commands = root.add_subparsers(dest="command", required=True)
    for name, module in MODULES.items():
        command = commands.add_parser(name, help=module.HELP, allow_abbrev=False)
        module.configure(command)
        command.add_argument("--repo", type=Path, default=argparse.SUPPRESS, help="discover from this directory (symlinks resolved)")
        command.add_argument(
            "--rev", default=argparse.SUPPRESS if repository else ".", help="read this repository revision; default: working copy (.)"
        )
    return root


def run(argv: Sequence[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    options = argv[: argv.index("--")] if "--" in argv else argv
    args = parser(repository=any(arg == "--repo" or arg.startswith("--repo=") for arg in options)).parse_args(argv)
    try:
        repository = None
        if args.repo is not None:
            repository = args.repo.resolve(strict=True)
            repository_root(repository)
        baseline = (
            read_baseline(args.directory, revision=args.rev, repository=repository, bootstrap=True)
            if args.command in BASELINE_VERBS
            else None
        )
        snapshot = baseline.snapshot if baseline is not None else load(args.directory, revision=args.rev, repository=repository)
    except (OSError, ValueError, GitError, SnapshotUsageError) as error:
        usage = isinstance(error, SnapshotUsageError)
        sys.stdout.write(f"{error}\n" if usage or isinstance(error, BusyError) else f"repository unavailable: {args.repo}: {error}\n")
        if args.command == "check" and args.ready:
            sys.stdout.write(unbuilt_checks())
        return 2 if usage else 3
    if snapshot.errors:
        for error in snapshot.errors:
            finding = Finding(Rule.LOAD_ERROR, error.subject, error.text, field_path=error.field_path, snapshot=snapshot.context)
            sys.stdout.write(finding.line() + finding.details() + "\n")
        sys.stdout.write("Integrity corrupt; no trustworthy base. Affected scope is named above.\n")
        if args.command == "check" and args.ready:
            sys.stdout.write(unbuilt_checks())
        return 3
    sys.stdout.write(snapshot.context.header())
    return VERBS[args.command](snapshot, args, baseline)


def main() -> None:
    raise SystemExit(run())
