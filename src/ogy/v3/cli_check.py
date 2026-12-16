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

__all__ = ["BASELINE", "HELP", "NAME", "check", "configure", "explanation", "invoke", "normalize", "plain_check", "static"]

if TYPE_CHECKING:
    from ogy.v3.snapshot import Snapshot
    from ogy.v3.storage import StorageBaseline


def nonempty(value: str) -> str:
    if not value.strip():
        message = "expected a non-empty selection"
        raise argparse.ArgumentTypeError(message)
    return value


NAME = "check"
BASELINE = False
HELP = "check a directory of v3 entries"


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("directory", type=Path)
    parser.add_argument("--ready", type=nonempty, metavar="flow/id", help="claim readiness of this flow and its dependencies")


def static(args: argparse.Namespace) -> str | None:
    del args
    return None


def normalize(args: argparse.Namespace) -> str | None:
    del args
    return None


def invoke(snapshot: Snapshot, args: argparse.Namespace, baseline: StorageBaseline | None = None) -> int:
    del baseline
    findings = check(snapshot)
    if args.ready and any(finding.category == "integrity" for finding in findings):
        sys.stdout.write(unbuilt_checks())
        for finding in findings:
            sys.stdout.write(finding.line() + finding.details() + "\n")
        sys.stdout.write("Integrity corrupt; no trustworthy base. Affected scope is named above.\n")
        return 3
    if args.ready:
        corrupt = any(finding.category == "integrity" for finding in findings)
        if not corrupt and (args.ready not in snapshot.entries or not args.ready.startswith("flow/")):
            finding = Finding(Rule.READINESS_TARGET, args.ready, "readiness claim must name a live flow", snapshot=snapshot.context)
            sys.stdout.write(unbuilt_checks())
            sys.stdout.write(finding.line() + finding.details() + "\n")
            return 1
        claim = Readiness(snapshot, args.ready, tuple(findings))
        sys.stdout.write(claim.render())
        return claim.exit_code
    for finding in findings:
        sys.stdout.write(finding.line() + finding.details() + "\n")
    if any(finding.category == "integrity" and finding.variant != Rule.HISTORY_FORK for finding in findings):
        sys.stdout.write("Integrity corrupt; no trustworthy base. Affected scope is named above.\n")
        return 3
    sys.stdout.write(computed_work(snapshot, findings).render())
    return 0
