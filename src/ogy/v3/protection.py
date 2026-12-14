"""R3 refuses replacement of approved meaning through ordinary batch writes."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from ogy.v3.approvals import current_content, matches
from ogy.v3.assignments import effective_snapshot, prescriptions
from ogy.v3.candidates import candidate_answer, candidate_options, reviewed_history
from ogy.v3.checks import check
from ogy.v3.identities import collision_key
from ogy.v3.inspections import fingerprint
from ogy.v3.links import Finding
from ogy.v3.model import Record, read_answers
from ogy.v3.rules import Rule
from ogy.v3.values import is_known, same_literal

if TYPE_CHECKING:
    from ogy.v3.snapshot import Snapshot
    from ogy.v3.values import Value


def fault(snapshot: Snapshot, variant: Rule, subject: str, text: str, *, decision: str = "", path: str = "") -> Finding:
    if not decision:
        decision = next((item.decision for item in prescriptions(snapshot) if item.target == subject), "")
    return Finding(variant, subject, text, addresses=(decision,) if decision else (), field_path=path, snapshot=snapshot.context)


def check_history(snapshot: Snapshot, candidate: Snapshot) -> list[Finding]:
    findings = []
    for address, entry in candidate.entries.items():
        before = snapshot.entries.get(address, Record({}))
        selected = candidate_answer(entry)
        if selected.text("chose") and is_known(selected.data) and not same_literal(selected.data, candidate_answer(before).data):
            findings.append(fault(snapshot, Rule.ASSENT, address, "raw answer fields cannot establish assent", path="answer"))
    for answer in reviewed_history(snapshot):
        before = snapshot.entries.get(answer.decision, Record({}))
        after = candidate.entries.get(answer.decision, Record({}))
        if not same_literal(candidate_answer(before).data, candidate_answer(after).data):
            findings.append(fault(snapshot, Rule.PROTECTED_HISTORY, answer.decision, "earlier answers cannot be edited", path="answer"))
        identity = answer.option.text("id")
        old = [option for option in candidate_options(before) if option.text("id") == identity]
        new = [option for option in candidate_options(after) if option.text("id") == identity]
        if (old and old != new) or (not old and new and new != [answer.option]):
            findings.append(
                fault(snapshot, Rule.PROTECTED_HISTORY, answer.decision, "reviewed options cannot be rewritten", path=f"options/{identity}")
            )
    for item in prescriptions(snapshot):
        before = current_content(snapshot, item.target, item.path)
        after = current_content(candidate, item.target, item.path)
        if not same_literal([before[0], before[1]], [after[0], after[1]]) and not matches(after, item.value):
            findings.append(
                fault(
                    snapshot,
                    Rule.PROTECTED_MEANING,
                    item.target,
                    "direct replacement of approved meaning",
                    decision=item.decision,
                    path=".".join(item.path),
                )
            )
    return findings


def check_removed(snapshot: Snapshot, members: list[Value]) -> tuple[Finding, ...]:
    findings = []
    reserved = {collision_key(identity) for identity in snapshot.reserved_ids}
    for member in members:
        if isinstance(member, dict) and "create" in member:
            address = member.get("address")
            if isinstance(address, str) and collision_key(address.partition("/")[2]) in reserved:
                findings.append(fault(snapshot, Rule.PROTECTION_RECORD, address, "removed identities cannot be reused", path="id"))
    return tuple(findings)


def protect_batch(snapshot: Snapshot, candidate: Snapshot) -> tuple[Snapshot | None, tuple[Finding, ...]]:
    """Preserve approved baselines; ordinary batches cannot activate new answers."""
    findings = check_history(snapshot, candidate)
    if findings:
        return None, tuple(findings)
    answers = reviewed_history(snapshot)
    projected = effective_snapshot(replace(candidate, answers=answers))
    findings.extend(check_history(snapshot, projected))
    # Preserve supplied history; rebuild transient projection state as the reader does.
    reloaded = replace(
        projected,
        entries=dict(sorted(projected.entries.items())),
        answers=snapshot.answers,
        reviewed_answers=None,
        selection_origins={},
        allocated_ids=frozenset(),
    )
    reloaded_findings = check(reloaded)
    if any(finding.check == "R1" for finding in reloaded_findings):
        findings.extend(reloaded_findings)
    raw_before = {answer.decision: answer.option for answer in read_answers(None, snapshot.entries)}
    findings.extend(
        fault(snapshot, Rule.ASSENT, answer.decision, "projection cannot establish raw assent", path="answer")
        for answer in read_answers(None, projected.entries)
        if raw_before.get(answer.decision) != answer.option
    )
    # A saved prescription must support later inspection, even when its meaning is unchanged.
    for item in prescriptions(projected):
        fingerprint(item.value)
    return (None, tuple(findings)) if findings else (projected, ())
