"""V3 built checks, scoped readiness and candidate previews."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import TYPE_CHECKING, cast

import any_yaml

from ogy.v3.checks import check, plain_check
from ogy.v3.git_reader import GitError, SnapshotUsageError, repository_root
from ogy.v3.links import Finding
from ogy.v3.model import Value, literal_data, record_data
from ogy.v3.mutations import preview_losses
from ogy.v3.readiness import Readiness, explanation, unbuilt_checks
from ogy.v3.rules import Rule
from ogy.v3.snapshot import load, require_contained
from ogy.v3.storage import read_baseline
from ogy.v3.storage_lock import BusyError
from ogy.v3.transactions import preview_batch
from ogy.v3.work import computed_work
from ogy.v3.writer import save_batch

__all__ = ["check", "explanation", "plain_check", "run"]

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ogy.v3.snapshot import Snapshot
    from ogy.v3.storage import StorageBaseline


def nonempty(value: str) -> str:
    if not value.strip():
        message = "expected a non-empty selection"
        raise argparse.ArgumentTypeError(message)
    return value


def parser(*, repository: bool = False) -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="ogy3", description="V3 requirements checker and candidate writer", allow_abbrev=False)
    root.add_argument("--repo", type=Path, help="discover from this directory (symlinks resolved); default: current directory")
    if repository:
        root.add_argument("--rev", default=".", help="read this repository revision; default: working copy (.)")
    commands = root.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="check a directory of v3 entries", allow_abbrev=False)
    check.add_argument("directory", type=Path)
    check.add_argument("--ready", type=nonempty, metavar="flow/id", help="claim readiness of this flow and its dependencies")
    show = commands.add_parser("show", help="print one v3 entry", allow_abbrev=False)
    show.add_argument("address", metavar="kind/id")
    show.add_argument("directory", type=Path, nargs="?", default=Path())
    put = commands.add_parser("put", help="validate and atomically save a candidate batch", allow_abbrev=False)
    put.add_argument("directory", type=Path)
    put.add_argument("--preview", action="store_true", help="preview only; save no files")
    put.add_argument("--file", type=Path, required=True, help="YAML or JSON batch file")
    for command in (check, show, put):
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
            read_baseline(args.directory, revision=args.rev, repository=repository, bootstrap=True) if args.command == "put" else None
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
    if args.command == "put":
        return preview_command(snapshot, args.file, root=None if args.preview else args.directory, baseline=baseline)
    if args.command == "show":
        entry = snapshot.entries.get(args.address)
        if entry is None:
            sys.stdout.write(f"not found: {args.address}\n")
            return 4
        sys.stdout.write(any_yaml.dump(literal_data(record_data(entry))))
        return 0
    return check_command(snapshot, args)


def check_command(snapshot: Snapshot, args: argparse.Namespace) -> int:
    findings = check(snapshot)
    corrupt = any(finding.category == "integrity" for finding in findings)
    if args.ready and corrupt:
        claim = Readiness(snapshot, args.ready, tuple(findings))
        sys.stdout.write(claim.render())
        return claim.exit_code
    if args.ready and (args.ready not in snapshot.entries or not args.ready.startswith("flow/")):
        finding = Finding(Rule.READINESS_TARGET, args.ready, "readiness claim must name a live flow", snapshot=snapshot.context)
        sys.stdout.write(unbuilt_checks())
        sys.stdout.write(finding.line() + finding.details() + "\n")
        return 1
    if args.ready:
        claim = Readiness(snapshot, args.ready, tuple(findings))
        sys.stdout.write(claim.render())
        return claim.exit_code
    for finding in findings:
        sys.stdout.write(finding.line() + finding.details() + "\n")
    sys.stdout.write(computed_work(snapshot, findings).render())
    if any(finding.category == "integrity" for finding in findings):
        sys.stdout.write("Integrity corrupt; no trustworthy base. Affected scope is named above.\n")
        return 3
    return 0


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


def main() -> None:
    raise SystemExit(run())
