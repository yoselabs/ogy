"""Pure R3 validation against snapshot-held authority and immutable reviewed meaning."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from ogy.v3.approvals import check_approvals, current_content, matches
from ogy.v3.assignments import effective_answers, effective_snapshot, prescriptions
from ogy.v3.candidates import candidate_answer, candidate_options
from ogy.v3.identities import collision_key
from ogy.v3.inspections import DisplayedBinding, Inspection, binding_value, check_inspection, fingerprint
from ogy.v3.links import Finding
from ogy.v3.model import Record
from ogy.v3.protection_records import AnswerEvent, ProtectedBatch, Receipt
from ogy.v3.rules import Rule
from ogy.v3.values import is_known, same_literal

if TYPE_CHECKING:
    from ogy.v3.snapshot import Snapshot
    from ogy.v3.values import Value


def review_binding(snapshot: Snapshot, batch: ProtectedBatch) -> Receipt:
    """Compute display content for comparison; this does not issue a trusted receipt."""
    cards = tuple(event.answer.decision for event in batch.answers) + tuple(claim.target for claim in batch.claims)
    displaced = {item.target for event in batch.answers for item in event.answer.supersedes}
    prior = {item.answer for event in batch.answers for item in event.answer.supersedes}
    addresses = sorted(
        {target for event in batch.answers for effects in (event.answer.option.sets(),) if isinstance(effects, dict) for target in effects}
        | set(cards)
        | displaced
        | {answer.decision for answer in snapshot.answers or effective_answers(snapshot) if answer.id in prior}
    )
    targets = tuple(DisplayedBinding(address, fingerprint(binding_value(snapshot, address))) for address in addresses)
    authority = snapshot.authority
    authority_hash = fingerprint(
        {
            "owner": authority.owner,
            "speaker": authority.speaker,
            "constitution": binding_value(snapshot, snapshot.context.constitution),
            "grants": [
                {"id": grant.id, "by": grant.by, "to": grant.to, "decisions": list(grant.decisions), "effective": grant.effective}
                for grant in authority.grants
            ],
        }
    )
    effects = fingerprint(
        {
            "members": batch.members,
            "answers": [
                {
                    "id": event.answer.id,
                    "decision": event.answer.decision,
                    "option": event.answer.option.data,
                    "by": event.by,
                    "delegated": event.delegated,
                    "condition": event.condition,
                    "effective": event.answer.effective,
                    "supersedes": [
                        {"answer": item.answer, "target": item.target, "fields": [list(path) for path in item.fields]}
                        for item in event.answer.supersedes
                    ],
                }
                for event in batch.answers
            ],
            "claims": [{"target": claim.target, "fields": [list(path) for path in claim.fields]} for claim in batch.claims],
        }
    )
    meaning = fingerprint(
        {
            "cards": list(cards),
            "format": snapshot.context.format,
            "revision": snapshot.context.revision,
            "constitution": snapshot.context.constitution,
            "display": [snapshot.entries.get(card, Record({})).data for card in cards],
            "targets": [{"address": target.address, "seen": target.seen} for target in targets],
            "effects": effects,
            "authority": authority_hash,
        }
    )
    return Receipt(cards, meaning, targets, effects, authority_hash, authority.owner)


def fault(snapshot: Snapshot, variant: Rule, subject: str, text: str, *, decision: str = "", path: str = "") -> Finding:
    variant = {
        Rule.ASSENT: Rule.ASSENT,
        Rule.PROTECTED_HISTORY: Rule.PROTECTED_HISTORY,
        Rule.PROTECTED_MEANING: Rule.PROTECTED_MEANING,
        Rule.UNRESOLVED_ACTIVATION: Rule.UNRESOLVED_ACTIVATION,
        Rule.AUTHORITY: Rule.AUTHORITY,
        Rule.PROTECTION_RECORD: Rule.PROTECTION_RECORD,
    }[variant]
    if not decision:
        decision = next((item.decision for item in prescriptions(snapshot) if item.target == subject), "")
    return Finding(variant, subject, text, addresses=(decision,) if decision else (), field_path=path, snapshot=snapshot.context)


def check_receipt(snapshot: Snapshot, batch: ProtectedBatch) -> list[Finding]:
    if not batch.claims and not any(not event.delegated for event in batch.answers) and batch.receipt is None:
        return []
    expected = review_binding(snapshot, batch)
    receipt = batch.receipt
    trusted = snapshot.authority
    if (
        not trusted.owner
        or not trusted.speaker
        or receipt is None
        or receipt != expected
        or receipt not in trusted.receipts
        or receipt.by != trusted.owner
    ):
        subject = expected.cards[0] if expected.cards else "batch"
        return [fault(snapshot, Rule.ASSENT, subject, "approval needs an authentic matching display and speaker")]
    # Shared inspection checks compare the retained effective target bindings, not caller assertions.
    existing = tuple(binding for binding in receipt.targets if binding.address in snapshot.subjects)
    if check_inspection(snapshot, Inspection(bindings=existing)):
        return [fault(snapshot, Rule.ASSENT, expected.cards[0], "approval display has stale effective bindings")]
    if batch.claims and trusted.speaker != trusted.owner:
        return [fault(snapshot, Rule.ASSENT, batch.claims[0].target, "only the owner may assert approval")]
    return []


def check_event(snapshot: Snapshot, candidate: Snapshot, event: AnswerEvent, used: set[str]) -> list[Finding]:
    answer = event.answer
    decision = answer.decision
    findings = []
    if not answer.id or answer.id in used:
        findings.append(fault(snapshot, Rule.PROTECTED_HISTORY, decision, "answer identities are append-only", path="answer"))
    used.add(answer.id)
    entry = snapshot.entries.get(decision, Record({}))
    selected = [option for option in candidate_options(entry) if option.text("id") == answer.option.text("id")]
    current = [
        option for option in candidate_options(candidate.entries.get(decision, Record({}))) if option.text("id") == answer.option.text("id")
    ]
    if (
        len(selected) != 1
        or not same_literal(selected[0].data, answer.option.data)
        or len(current) != 1
        or not same_literal(current[0].data, answer.option.data)
    ):
        findings.append(fault(snapshot, Rule.ASSENT, decision, "selected meaning was not the displayed option", path="answer"))
    if event.condition not in {"pending", "effective"} or answer.effective != (event.condition == "effective"):
        findings.append(fault(snapshot, Rule.UNRESOLVED_ACTIVATION, decision, "pending conditions cannot activate", path="answer"))
    if answer.effective and not is_known(answer.option.sets()):
        findings.append(fault(snapshot, Rule.UNRESOLVED_ACTIVATION, decision, "selected effects contain unresolved values", path="answer"))
    authority = snapshot.authority
    owner = bool(authority.owner) and event.by == authority.owner == authority.speaker and not event.delegated
    grants = [grant for grant in authority.grants if grant.id == event.delegated]
    delegated = (
        event.by == authority.speaker
        and event.by != authority.owner
        and len(grants) == 1
        and grants[0].by == authority.owner
        and bool(authority.owner)
        and grants[0].to == event.by
        and grants[0].effective
        and decision in grants[0].decisions
        and decision in snapshot.entries
        and all(target.startswith("decision/") and target in snapshot.entries for target in grants[0].decisions)
        and not any(prior.decision == decision for prior in effective_answers(snapshot))
        and not answer.supersedes
        and not answer.option.child("delegates").data
    )
    if not owner and not delegated:
        findings.append(fault(snapshot, Rule.AUTHORITY, decision, "answer exceeds trusted identity or bounded grant", path="answer"))
    return findings


def check_history(snapshot: Snapshot, candidate: Snapshot) -> list[Finding]:
    findings = []
    for address, entry in candidate.entries.items():
        before = snapshot.entries.get(address, Record({}))
        selected = candidate_answer(entry)
        if selected.text("chose") and is_known(selected.data) and not same_literal(selected.data, candidate_answer(before).data):
            findings.append(fault(snapshot, Rule.ASSENT, address, "raw answer fields cannot establish assent", path="answer"))
    for answer in snapshot.answers or effective_answers(snapshot):
        before = snapshot.entries.get(answer.decision, Record({}))
        after = candidate.entries.get(answer.decision, Record({}))
        if not same_literal(candidate_answer(before).data, candidate_answer(after).data):
            findings.append(fault(snapshot, Rule.PROTECTED_HISTORY, answer.decision, "earlier answers cannot be edited", path="answer"))
        identity = answer.option.text("id")
        old: list[Value] = [option.data for option in candidate_options(before) if option.text("id") == identity]
        new: list[Value] = [option.data for option in candidate_options(after) if option.text("id") == identity]
        if (old and not same_literal(old, new)) or (not old and new and not same_literal(new, [answer.option.data])):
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


def protect_batch(snapshot: Snapshot, candidate: Snapshot, batch: ProtectedBatch) -> tuple[Snapshot | None, tuple[Finding, ...]]:
    """Validate authority and protected meaning on the complete after-projection view."""
    findings = check_history(snapshot, candidate) + check_receipt(snapshot, batch)
    used = {answer.id for answer in snapshot.answers or effective_answers(snapshot)}
    for event in batch.answers:
        if not event.answer.id or event.answer.id in used:
            findings.append(
                fault(snapshot, Rule.PROTECTED_HISTORY, event.answer.decision, "answer identities are append-only", path="answer")
            )
        used.add(event.answer.id)
    claimed = replace(candidate, approval_claims=(*snapshot.approval_claims, *batch.claims))
    if batch.claims and any(finding.subject in {claim.target for claim in batch.claims} for finding in check_approvals(claimed)):
        findings.append(fault(snapshot, Rule.ASSENT, batch.claims[0].target, "claimed approval has no matching effective meaning"))
    if findings:
        return None, tuple(findings)
    raw = tuple(candidate.answers if candidate.answers is not None else effective_answers(candidate))
    answers = (*raw, *(event.answer for event in batch.answers))
    candidate = replace(candidate, answers=answers, approval_claims=(*snapshot.approval_claims, *batch.claims))
    projected = effective_snapshot(candidate)
    used = {answer.id for answer in snapshot.answers or effective_answers(snapshot)}
    for event in batch.answers:
        findings.extend(check_event(snapshot, projected, event, used))
    findings.extend(check_activation(snapshot, projected, batch))
    findings.extend(
        finding
        for finding in check_history(snapshot, projected)
        if finding.variant != Rule.PROTECTED_MEANING or not batch.answers or any(event.delegated for event in batch.answers)
    )
    findings.extend(
        check_removed(
            replace(snapshot, reserved_ids=projected.reserved_ids),
            [{"address": target, "create": {}} for target in projected.entries if target not in snapshot.entries],
        )
    )
    if findings:
        return None, tuple(findings)
    candidate = projected
    if batch.claims:
        invalid = [finding for finding in check_approvals(candidate) if finding.subject in {claim.target for claim in batch.claims}]
        if invalid:
            return None, tuple(
                fault(snapshot, Rule.ASSENT, finding.subject, "claimed approval has no matching effective meaning", path=finding.field_path)
                for finding in invalid
            )
    return candidate, ()


def check_activation(snapshot: Snapshot, candidate: Snapshot, batch: ProtectedBatch) -> list[Finding]:
    """Every newly effective answer and prescription must match a validated final event."""
    before = effective_snapshot(snapshot)
    old_answers = {answer.id: answer for answer in effective_answers(before)}
    events = {event.answer.id: event.answer for event in batch.answers if event.answer.effective}
    findings = []
    for answer in effective_answers(candidate):
        old = old_answers.get(answer.id)
        if old == answer:
            continue
        event = events.get(answer.id)
        if event != answer:
            findings.append(fault(snapshot, Rule.ASSENT, answer.decision, "new effective answer has no matching authority", path="answer"))
    raw_before = {answer.decision: answer.option for answer in effective_answers(replace(snapshot, answers=None))}
    findings.extend(
        fault(snapshot, Rule.ASSENT, answer.decision, "projection cannot establish raw assent", path="answer")
        for answer in effective_answers(replace(candidate, answers=None))
        if raw_before.get(answer.decision) != answer.option
    )
    old_fields = {(item.answer, item.target, item.path): fingerprint(item.value) for item in prescriptions(before)}
    for item in prescriptions(candidate):
        if old_fields.get((item.answer, item.target, item.path)) == fingerprint(item.value):
            continue
        event = events.get(item.answer)
        if event is None or event.decision != item.decision or not matches(current_content(candidate, item.target, item.path), item.value):
            findings.append(
                fault(snapshot, Rule.ASSENT, item.target, "effective prescription has no matching authority", decision=item.decision)
            )
    return findings
