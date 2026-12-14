"""One full v3 check, reused by readiness, projections and candidate previews."""

from __future__ import annotations

from ogy.v3.approvals import check_approvals
from ogy.v3.assignments import check_assignments, duplicate_answer_ids, projection, projection_sources
from ogy.v3.choices import check_choices
from ogy.v3.data import check_data
from ogy.v3.flows import check_flow
from ogy.v3.links import Finding, check_links, entry_findings
from ogy.v3.reasons import check_reasons
from ogy.v3.rules import Rule
from ogy.v3.states import check_states
lazy from ogy.v3.snapshot import Snapshot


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
    if any(error.subject_collision for error in snapshot.errors):
        return findings
    for flow in snapshot.flows():
        findings.extend(check_flow(snapshot, flow))
    findings.extend(check_states(snapshot))
    findings.extend(check_reasons(snapshot))
    findings.extend(check_data(snapshot))
    findings.extend(check_choices(snapshot))
    findings.extend(check_assignments(snapshot))
    findings.extend(check_approvals(snapshot))
    return sorted(set(findings))


def check(snapshot: Snapshot) -> list[Finding]:
    findings = plain_check(snapshot)
    if any(error.subject_collision for error in snapshot.errors) or duplicate_answer_ids(snapshot.answers or ()):
        return findings
    findings += check_links(snapshot, plain_check, projection_options=projection_sources)
    if snapshot.answers is None and snapshot.approval_claims:
        approval_baseline = projection(snapshot).prescriptions
        # Compare each evidence source independently before deduplicating projected findings.
        findings += check_links(
            snapshot,
            lambda candidate: check_approvals(candidate, evidence=approval_baseline),
            projection_options=projection_sources,
        )
    return sorted(set(findings))
