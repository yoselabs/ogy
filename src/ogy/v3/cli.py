"""Read-only v3 commands; entry text is never executed."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import any_yaml

from ogy.v3.flows import check_flow
from ogy.v3.graph import dependencies
from ogy.v3.links import Finding, check_links, entry_findings
from ogy.v3.snapshot import load
from ogy.v3.states import check_states

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ogy.v3.snapshot import Snapshot


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="ogy3", description="Read-only v3 requirements checker", allow_abbrev=False)
    commands = root.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="check a directory of v3 entries", allow_abbrev=False)
    check.add_argument("directory", type=Path)
    check.add_argument("--ready", metavar="flow/id", help="claim structural readiness of this flow and its dependencies")
    show = commands.add_parser("show", help="print one v3 entry", allow_abbrev=False)
    show.add_argument("address", metavar="kind/id")
    show.add_argument("directory", type=Path, nargs="?", default=Path())
    return root


def plain_check(snapshot: Snapshot) -> list[Finding]:
    findings = entry_findings(snapshot)
    for flow in snapshot.flows():
        findings.extend(check_flow(snapshot, flow))
    findings.extend(check_states(snapshot))
    return sorted(set(findings))


def check(snapshot: Snapshot) -> list[Finding]:
    return sorted(set(plain_check(snapshot) + check_links(snapshot, plain_check)))


def run(argv: Sequence[str] | None = None) -> int:
    args = parser().parse_args(argv)
    snapshot = load(args.directory)
    if snapshot.errors:
        sys.stdout.write("\n".join(snapshot.errors) + "\n")
        return 3
    if args.command == "show":
        entry = snapshot.entries.get(args.address)
        if entry is None:
            sys.stdout.write(f"not found: {args.address}\n")
            return 4
        sys.stdout.write(any_yaml.dump(entry.data))
        return 0
    findings = check(snapshot)
    if args.ready:
        if args.ready not in snapshot.entries or not args.ready.startswith("flow/"):
            sys.stdout.write(f"C1 {args.ready} readiness claim must name a live flow\n")
            return 1
        included = dependencies(snapshot, args.ready)
        findings = [finding for finding in findings if any(address.split("#")[0] in included for address in finding.addresses)]
    for finding in findings:
        sys.stdout.write(finding.line() + "\n")
    blocked = any(not (finding.hint or finding.accepted_by) for finding in findings)
    if args.ready and not blocked:
        sys.stdout.write("ready\n")
    return 3 if any(finding.check == "R1" for finding in findings) else int(blocked)


def main() -> None:
    raise SystemExit(run())
