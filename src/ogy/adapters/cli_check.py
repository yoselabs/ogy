"""The v3 check verb: built checks and scoped readiness."""

from __future__ import annotations

from typing import Annotated
lazy from pathlib import Path

import verbs
from pydantic import Field
from verb_cli import POSITIONAL

from ogy.adapters.command_output import Out, print_findings
from ogy.adapters.refusals import UsageRefusedError
from ogy.adapters.verb_run import execute, locate
from ogy.check.checks import check as run_checks
from ogy.check.readiness import Readiness, unbuilt_checks
from ogy.check.work import computed_work
from ogy.effective.links import Finding
from ogy.entries.rules import Rule
lazy from ogy.storage.snapshot import Snapshot
lazy from ogy.storage.storage import StorageBaseline

__all__ = ["NAME", "Check"]

NAME = "check"


def body(out: Out, snapshot: Snapshot, ready: str | None) -> int:
    findings = run_checks(snapshot)
    if ready and any(finding.category == "integrity" for finding in findings):
        out.write(unbuilt_checks())
        print_findings(findings, out, corrupt=True)
        return 3
    if ready:
        if ready not in snapshot.entries or not ready.startswith("flow/"):
            finding = Finding(Rule.READINESS_TARGET, ready, "readiness claim must name a live flow", snapshot=snapshot.context)
            out.write(unbuilt_checks())
            print_findings([finding], out)
            return 1
        claim = Readiness(snapshot, ready, tuple(findings))
        out.write(claim.render())
        return claim.exit_code
    corrupt = any(finding.category == "integrity" and finding.variant != Rule.HISTORY_FORK for finding in findings)
    print_findings(findings, out, corrupt=corrupt)
    if corrupt:
        return 3
    out.write(computed_work(snapshot, findings).render(snapshot))
    return 0


class Check:
    @verbs.read(open_world=False)
    def check(
        self,
        directory: Annotated[Path, POSITIONAL, Field(description="the directory of entries to check")],
        *,
        ready: Annotated[str | None, Field(description="claim readiness of this flow and its dependencies (flow/id)")] = None,
    ) -> verbs.Outcome:
        """Check a directory of v3 entries: findings and the work that remains. Exit 0 clean, 1 findings."""
        if ready is not None and not ready.strip():
            message = "--ready: expected a non-empty selection"
            raise UsageRefusedError(message)

        def run(out: Out, snapshot: Snapshot, baseline: StorageBaseline | None) -> int:
            del baseline
            return body(out, snapshot, ready)

        target = verbs.shared()
        return execute(target, locate(target, directory), run, unbuilt=unbuilt_checks() if ready else "")
