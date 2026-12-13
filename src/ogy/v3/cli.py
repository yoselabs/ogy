"""V3 checks with explicitly selected trusted execution."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, cast

import any_yaml

from ogy.v3.checks import check, plain_check
from ogy.v3.execution import execute
from ogy.v3.git_reader import SnapshotUsageError
from ogy.v3.links import Finding
from ogy.v3.model import Value, literal_data, record_data
from ogy.v3.readiness import Readiness, explanation
from ogy.v3.rules import Rule
from ogy.v3.snapshot import load
from ogy.v3.transactions import preview_batch
from ogy.v3.work import computed_work

__all__ = ["check", "explanation", "plain_check", "run"]

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ogy.v3.snapshot import Snapshot


def nonempty(value: str) -> str:
    if not value.strip():
        message = "expected a non-empty selection"
        raise argparse.ArgumentTypeError(message)
    return value


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="ogy3", description="Read-only v3 requirements checker", allow_abbrev=False)
    commands = root.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="check a directory of v3 entries", allow_abbrev=False)
    check.add_argument("directory", type=Path)
    check.add_argument("--ready", type=nonempty, metavar="flow/id", help="claim readiness of this flow and its dependencies")
    check.add_argument("--observations", action="store_true", help="include source observations in a readiness claim")
    check.add_argument(
        "--run", action="append", type=nonempty, metavar="host#verify/index", help="explicitly run one declared trusted revision contract"
    )
    show = commands.add_parser("show", help="print one v3 entry", allow_abbrev=False)
    show.add_argument("address", metavar="kind/id")
    show.add_argument("directory", type=Path, nargs="?", default=Path())
    put = commands.add_parser("put", help="validate an atomic candidate batch without saving", allow_abbrev=False)
    put.add_argument("directory", type=Path)
    put.add_argument("--preview", action="store_true", required=True, help="preview only; no storage writer exists")
    put.add_argument("--file", type=Path, required=True, help="YAML or JSON batch file")
    for command in (check, show, put):
        command.add_argument("--rev", default=".", help="read this repository revision; default: working copy (.)")
    return root


def requested_execution(snapshot: Snapshot, selection: str) -> Snapshot:
    match = re.fullmatch(r"([^#]+)#verify/(0|[1-9][0-9]*)", selection)
    if match is None:
        parser().error("--run requires host#verify/index")
    host, index = match[1], int(match[2])
    if host not in snapshot.entries or index >= len(snapshot.entries[host].records("verify")):
        parser().error("--run must select a declared contract")
    outcome = execute(snapshot, host, index)
    recorded = outcome.claim.recorded
    if recorded is None:
        message = "execution returned no evidence record"
        raise RuntimeError(message)
    sys.stdout.write(
        json.dumps(
            {
                "host": host,
                "contract": index,
                "recorded": {"bindings": literal_data(recorded.bindings.data), "result": recorded.result},
                "reason": outcome.reason,
                "scope": "Run exit only; detached descendants are not tracked.",
            }
        )
        + "\n"
    )
    other_claims = tuple(claim for claim in snapshot.evidence_claims if (claim.host, claim.contract) != (host, index))
    return replace(snapshot, evidence_claims=(*other_claims, outcome.claim), requested_contracts=((host, index),))


def run(argv: Sequence[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.command == "check" and args.run and len(args.run) > 1:
        parser().error("--run may only be specified once")
    if args.command == "check" and args.observations and not args.ready:
        parser().error("--observations requires --ready")
    try:
        snapshot = load(args.directory, revision=args.rev)
    except SnapshotUsageError as error:
        sys.stdout.write(f"{error}\n")
        return 2
    if snapshot.errors:
        for error in snapshot.errors:
            finding = Finding(Rule.LOAD_ERROR, error.subject, error.text, field_path=error.field_path, snapshot=snapshot.context)
            sys.stdout.write(finding.line() + finding.details() + "\n")
        sys.stdout.write("Integrity corrupt; no trustworthy base. Affected scope is named above.\n")
        return 3
    sys.stdout.write(snapshot.context.header())
    if args.command == "put":
        return preview_command(snapshot, args.file)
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
        claim = Readiness(snapshot, args.ready, tuple(findings), args.observations)
        sys.stdout.write(claim.render())
        return claim.exit_code
    if args.ready and (args.ready not in snapshot.entries or not args.ready.startswith("flow/")):
        finding = Finding(Rule.READINESS_TARGET, args.ready, "readiness claim must name a live flow", snapshot=snapshot.context)
        sys.stdout.write(finding.line() + finding.details() + "\n")
        return 1
    if args.run and not corrupt:
        snapshot = requested_execution(snapshot, args.run[0])
        findings = check(snapshot)
    if args.ready:
        claim = Readiness(snapshot, args.ready, tuple(findings), args.observations)
        sys.stdout.write(claim.render())
        return claim.exit_code
    for finding in findings:
        sys.stdout.write(finding.line() + finding.details() + "\n")
    sys.stdout.write(computed_work(snapshot, findings).render())
    if any(finding.category == "integrity" for finding in findings):
        sys.stdout.write("Integrity corrupt; no trustworthy base. Affected scope is named above.\n")
        return 3
    return int(bool(args.run) and any(f.category == "verification" and not (f.hint or f.accepted_by) for f in findings))


def preview_command(snapshot: Snapshot, path: Path) -> int:
    try:
        # Plain values fit Value; the cast widens invariant mutable containers.
        batch = cast("Value", any_yaml.load_plain(path.read_text(encoding="utf-8")))
    except (OSError, UnicodeError, ValueError, any_yaml.YAMLError) as error:
        finding = Finding(Rule.BATCH_SHAPE, "batch", str(error), occurrence=("input",), snapshot=snapshot.context)
        sys.stdout.write(finding.line() + finding.details() + "\n")
        return 3
    result = preview_batch(snapshot, batch)
    for finding in result.findings:
        sys.stdout.write(finding.line() + finding.details() + "\n")
    if result.snapshot is None:
        return 3
    sys.stdout.write("preview valid; no files saved\n")
    return 0


def main() -> None:
    raise SystemExit(run())
