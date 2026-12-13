"""V3 checks with explicitly selected trusted execution."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

import any_yaml

from ogy.v3.approvals import check_approvals
from ogy.v3.assignments import check_assignments, duplicate_answer_ids
from ogy.v3.choices import check_choices
from ogy.v3.data import check_data
from ogy.v3.definitions import check_definitions
from ogy.v3.evidence import check_evidence, check_success
from ogy.v3.execution import execute
from ogy.v3.flows import check_flow
from ogy.v3.graph import dependency_paths
from ogy.v3.links import Finding, check_links, entry_findings
from ogy.v3.model import literal_data
from ogy.v3.observations import check_observations
from ogy.v3.reasons import check_reasons
from ogy.v3.rules import Rule
from ogy.v3.snapshot import SnapshotUsageError, load
from ogy.v3.states import check_states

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
    selection = check.add_mutually_exclusive_group()
    selection.add_argument("--ready", type=nonempty, metavar="flow/id", help="claim structural readiness of this flow and its dependencies")
    selection.add_argument(
        "--run", action="append", type=nonempty, metavar="host#verify/index", help="explicitly run one declared trusted revision contract"
    )
    show = commands.add_parser("show", help="print one v3 entry", allow_abbrev=False)
    show.add_argument("address", metavar="kind/id")
    show.add_argument("directory", type=Path, nargs="?", default=Path())
    for command in (check, show):
        command.add_argument("--rev", default=".", help="read this repository revision; default: working copy (.)")
    return root


def plain_check(snapshot: Snapshot) -> list[Finding]:
    duplicates = duplicate_answer_ids(snapshot.answers or ())
    if duplicates:
        return [
            Finding(
                Rule.DUPLICATE_ANSWER,
                "answers",
                f"duplicate answer id {identity}",
                occurrence=("answers", identity),
                snapshot=snapshot.context,
            )
            for identity in duplicates
        ]
    findings = entry_findings(snapshot)
    for flow in snapshot.flows():
        findings.extend(check_flow(snapshot, flow))
    findings.extend(check_states(snapshot))
    findings.extend(check_reasons(snapshot))
    findings.extend(check_data(snapshot))
    findings.extend(check_choices(snapshot))
    findings.extend(check_definitions(snapshot))
    findings.extend(check_observations(snapshot))
    findings.extend(check_assignments(snapshot))
    findings.extend(check_approvals(snapshot))
    findings.extend(check_evidence(snapshot))
    findings.extend(check_success(snapshot))
    return sorted({replace(finding, snapshot=snapshot.context) for finding in findings})


def check(snapshot: Snapshot) -> list[Finding]:
    return sorted(set(plain_check(snapshot) + check_links(snapshot, plain_check)))


def explanation(finding: Finding, paths: dict[str, tuple[str, ...]]) -> str:
    target = next((address for address in (finding.result, finding.subject, *finding.addresses) if address in paths), None)
    if target is None:
        target = next(address.split("#")[0] for address in finding.addresses if address.split("#")[0] in paths)
    path = paths[target]
    group = f" | obligation: {finding.obligation}" if finding.obligation else ""
    return f"{finding.line()}{finding.details()}{group} | via: {' -> '.join(path)}"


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
    try:
        snapshot = load(args.directory, revision=args.rev)
    except SnapshotUsageError as error:
        sys.stdout.write(f"{error}\n")
        return 2
    if snapshot.errors:
        for error in snapshot.errors:
            finding = Finding(Rule.LOAD_ERROR, error.subject, error.text, field_path=error.field_path, snapshot=snapshot.context)
            sys.stdout.write(finding.line() + finding.details() + "\n")
        return 3
    sys.stdout.write(snapshot.context.header())
    if args.command == "show":
        entry = snapshot.entries.get(args.address)
        if entry is None:
            sys.stdout.write(f"not found: {args.address}\n")
            return 4
        sys.stdout.write(any_yaml.dump(literal_data(entry.data)))
        return 0
    if args.run:
        snapshot = requested_execution(snapshot, args.run[0])
    findings = check(snapshot)
    paths: dict[str, tuple[str, ...]] = {}
    if args.ready and not duplicate_answer_ids(snapshot.answers or ()):
        if args.ready not in snapshot.entries or not args.ready.startswith("flow/"):
            finding = Finding(Rule.READINESS_TARGET, args.ready, "readiness claim must name a live flow", snapshot=snapshot.context)
            sys.stdout.write(finding.line() + finding.details() + "\n")
            return 1
        paths = dependency_paths(snapshot, args.ready)
        findings = [finding for finding in findings if any(address.split("#")[0] in paths for address in finding.addresses)]
        findings.sort(key=lambda finding: (finding.subject, finding.obligation, finding.check, finding.result, finding.identity))
    for finding in findings:
        sys.stdout.write((explanation(finding, paths) if paths else finding.line() + finding.details()) + "\n")
    blocked = any(
        not (finding.hint or finding.accepted_by) and (not args.ready or finding.category in {"structure", "integrity"})
        for finding in findings
    )
    if args.ready and not blocked:
        sys.stdout.write("ready\n")
    return 3 if any(finding.check == "R1" for finding in findings) else int(blocked)


def main() -> None:
    raise SystemExit(run())
