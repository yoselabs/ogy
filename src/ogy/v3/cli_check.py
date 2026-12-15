"""The v3 check verb: built checks and scoped readiness."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from ogy.v3.checks import check, plain_check
from ogy.v3.links import Finding
from ogy.v3.readiness import Readiness, explanation, unbuilt_checks
from ogy.v3.rules import Rule
from ogy.v3.work import computed_work

__all__ = ["HELP", "check", "check_command", "configure", "explanation", "plain_check"]

if TYPE_CHECKING:
    from ogy.v3.snapshot import Snapshot
    from ogy.v3.storage import StorageBaseline


def nonempty(value: str) -> str:
    if not value.strip():
        message = "expected a non-empty selection"
        raise argparse.ArgumentTypeError(message)
    return value


HELP = "check a directory of v3 entries"


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("directory", type=Path)
    parser.add_argument("--ready", type=nonempty, metavar="flow/id", help="claim readiness of this flow and its dependencies")


def check_command(snapshot: Snapshot, args: argparse.Namespace, baseline: StorageBaseline | None = None) -> int:
    del baseline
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
