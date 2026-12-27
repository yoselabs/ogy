"""The v3 check verb: built checks and scoped readiness."""

from __future__ import annotations

from typing import Annotated
lazy from pathlib import Path

import verbs
from pydantic import Field
from verb_cli import POSITIONAL

from ogy.adapters.command_output import Out, print_findings
from ogy.adapters.refusals import UsageRefusedError, refusal
from ogy.adapters.same_answers import told
from ogy.adapters.verb_run import EarlierError, execute, load_earlier, locate
from ogy.check.checks import check as run_checks
from ogy.check.readiness import Readiness, unbuilt_checks
from ogy.check.work import computed_work
from ogy.effective.links import Finding
from ogy.entries.rules import Rule
from ogy.review.review_history import changed_cards
lazy from ogy.storage.snapshot import Snapshot
lazy from ogy.storage.storage import StorageBaseline

__all__ = ["NAME", "Check"]

NAME = "check"


def backlog_of(snapshot: Snapshot, since: str) -> frozenset[Finding]:
    """The findings of the same base at revision `since`, computed by the same program."""
    if snapshot.storage_root is None:
        raise refusal(2, f"--since {since}: this base has no directory to read at that revision\n")
    try:
        older = load_earlier(snapshot.storage_root, since, snapshot.repository)
    except EarlierError as error:
        reason = f"no readable base at that revision: {error.errors[0].text}" if error.errors else error.detail
        raise refusal(2, f"--since {since}: {reason}\n") from error
    return frozenset(run_checks(older))


def body(out: Out, snapshot: Snapshot, ready: str | None, since: str | None = None) -> int:
    findings = run_checks(snapshot)
    old = backlog_of(snapshot, since) if since else frozenset()
    backlog = sum(finding in old for finding in findings)
    findings = [finding for finding in findings if finding not in old]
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
    if snapshot.two_ways:
        files = " ".join(map(str, snapshot.two_ways))
        out.write(f"Next: git checkout --ours -- {files}; git add {files} (both sides of each hold the same content)\n")
    if corrupt:
        return 3
    for line in told(snapshot):
        out.write(line)
    if since:
        out.write(f"backlog since {since}: {backlog} older findings (not shown)\n")
    with snapshot.trusted_index() as indexed:  # only reads from here: review's comparison projects every answered card (ogy-e9kc)
        out.write(computed_work(indexed, findings, changed_cards(indexed)).render(indexed))
    # A clash nobody settled: it fails the commit hook and the gate (both run plain check), backlog or not.
    return 1 if snapshot.forks or (since and any(finding.variant.blocking for finding in findings)) else 0


class Check:
    @verbs.read(open_world=False)
    def check(
        self,
        directory: Annotated[Path, POSITIONAL, Field(description="the directory of entries to check")],
        *,
        ready: Annotated[str | None, Field(description="claim readiness of this flow and its dependencies (flow/id)")] = None,
        since: Annotated[
            str | None, Field(description="report only findings this revision did not have; older ones are counted as backlog")
        ] = None,
    ) -> verbs.Outcome:
        """Check a directory of v3 entries: findings and the work that remains. Exit 0 clean, 1 findings or a clash."""
        if since is not None and (not since.strip() or ready is not None):
            message = "--since: expected a revision, and not together with --ready"
            raise UsageRefusedError(message)
        if ready is not None and not ready.strip():
            message = "--ready: expected a non-empty selection"
            raise UsageRefusedError(message)

        def run(out: Out, snapshot: Snapshot, baseline: StorageBaseline | None) -> int:
            del baseline
            return body(out, snapshot, ready, since)

        target = verbs.shared()
        return execute(target, locate(target, directory), run, unbuilt=unbuilt_checks() if ready else "")
