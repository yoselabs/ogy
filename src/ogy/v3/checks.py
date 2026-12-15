"""One full v3 check, reused by readiness, projections and candidate previews."""

from __future__ import annotations

from dataclasses import replace
from functools import partial
from typing import Literal

from ogy.v3.approvals import check_approvals, check_proposed_claims
from ogy.v3.assignments import check_assignments, duplicate_answer_ids, projection_sources
from ogy.v3.candidates import CreationConflictError, creations
from ogy.v3.choices import check_choices
from ogy.v3.data import check_data
from ogy.v3.flows import FlowAnalysis, check_flow
from ogy.v3.forks import implicated
from ogy.v3.links import Finding, check_links, entry_findings, once_per_snapshot
from ogy.v3.reasons import check_reasons
from ogy.v3.rules import Rule
from ogy.v3.snapshot import LoadError, validate_context
from ogy.v3.states import check_states
lazy from ogy.v3.history import History
lazy from ogy.v3.snapshot import Snapshot


def refuse_forks(snapshot: Snapshot) -> tuple[Finding, ...]:
    return tuple(
        Finding(
            Rule.HISTORY_FORK,
            target,
            f"history fork for {target}: {', '.join(keys)}; resolve it first",
            occurrence=("history-fork", target),
            snapshot=snapshot.context,
        )
        for target, keys in sorted(snapshot.forks.items())
    )


def check_base(snapshot: Snapshot) -> tuple[Finding, ...]:
    """Storage-bound edits require a real base; projections remain valid for exploration."""
    if not snapshot.hypothetical:
        return ()
    return (
        Finding(
            Rule.INSPECTED_TARGET,
            "batch",
            "a hypothetical projection cannot authorize a save; inspect the stored base",
            field_path="inspection",
            occurrence=("inspection", "hypothetical-base"),
            snapshot=snapshot.context,
        ),
    )


def plain_check(
    snapshot: Snapshot, *, stored: bool = False, inherited: Snapshot | None = None, creation_history: History | None = None
) -> list[Finding]:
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
    findings = [*refuse_forks(snapshot), *entry_findings(snapshot, stored=stored, inherited=inherited, creation_history=creation_history)]
    if any(error.subject_collision for error in snapshot.errors):
        return findings
    analysis = FlowAnalysis.build(snapshot)
    for flow in analysis.flows:
        findings.extend(check_flow(snapshot, flow, analysis))
    findings.extend(check_states(snapshot, analysis))
    findings.extend(check_reasons(snapshot, analysis.flows))
    findings.extend(check_data(snapshot))
    findings.extend(check_choices(snapshot))
    findings.extend(check_assignments(snapshot))
    findings.extend(check_approvals(snapshot))
    return sorted(set(findings))


def check(
    snapshot: Snapshot,
    *,
    mode: Literal["candidate", "storage", "projection"] | None = None,
    inherited: Snapshot | None = None,
    creation_history: History | None = None,
) -> list[Finding]:
    """Check one view: typed hypotheses, direct candidates, or the history storage can reconstruct."""
    mode = mode or ("projection" if snapshot.hypothetical else "candidate")
    if creation_history is not None:
        snapshot = replace(snapshot, history=creation_history.reviewed(snapshot.entries))
    try:
        creations(snapshot.history, excluded=implicated(snapshot)[1])
    except CreationConflictError as error:
        return [Finding(Rule.DUPLICATE_CREATION, error.target, str(error), snapshot=snapshot.context)]
    try:
        validate_context({"format": snapshot.context.format, "constitution": snapshot.context.constitution})
    except ValueError as error:
        snapshot = replace(snapshot, errors=[*snapshot.errors, LoadError("base.yml", str(error))])
    if mode == "storage":
        snapshot = replace(
            snapshot,
            entries=dict(sorted(snapshot.entries.items())),
            answers=None,
            selection_origins={},
            allocated_ids=frozenset(),
            hypothetical=False,
        )
    inherited = inherited if mode == "candidate" and inherited is not None and inherited.hypothetical else None
    inspect = partial(plain_check, creation_history=creation_history) if creation_history is not None else plain_check
    with snapshot.trusted_index() as indexed:  # its options are projected many times: each adds only what it changes (ogy-e9kc)
        findings = inspect(indexed, stored=mode != "projection", inherited=inherited)
        if any(error.subject_collision for error in indexed.errors) or duplicate_answer_ids(indexed.answers or ()):
            return findings
        findings += check_links(
            indexed, once_per_snapshot(inspect), projection_options=projection_sources, creation_history=creation_history
        )
        if indexed.approval_claims:
            # Independent comparisons retain nested failures hidden by an ancestor's other failure.
            findings += check_proposed_claims(indexed)
            findings += check_links(
                indexed,
                once_per_snapshot(check_proposed_claims),
                projection_options=projection_sources,
                creation_history=creation_history,
            )
        return sorted(set(findings))
