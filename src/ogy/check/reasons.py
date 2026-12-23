"""Reason completeness and rooted justification for behavior and modeled data."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.effective.assignments import effective_answers
from ogy.effective.links import Finding, walked
from ogy.entries.directed_graph import reachable
from ogy.entries.model import KINDS
from ogy.entries.rules import Rule
from ogy.entries.schema import fields_of
from ogy.entries.values import is_known

if TYPE_CHECKING:
    from ogy.entries.model import Record
    from ogy.storage.snapshot import Snapshot


def constitutional(snapshot: Snapshot, entry: Record) -> bool:
    """A decision in the constitution's area: a principle."""
    return entry.text("kind") == "decision" and f"area/{entry.text('area')}" == snapshot.context.constitution


def foundational(snapshot: Snapshot, entry: Record) -> bool:
    return constitutional(snapshot, entry) and "because" not in entry.data


def grounded(snapshot: Snapshot) -> set[str]:
    answered = {answer.decision for answer in effective_answers(snapshot)}
    roots = {
        address
        for address, entry in snapshot.entries.items()
        if entry.text("kind") == "pain" or (foundational(snapshot, entry) and address in answered)
    }
    reverse: dict[str, set[str]] = {}
    for address, entry in snapshot.entries.items():
        for reason in entry.strings("because"):
            if reason in snapshot.entries and snapshot.entries[reason].text("kind") in {"pain", "decision"}:
                reverse.setdefault(reason, set()).add(address)
    return reachable(roots, reverse)


def check_reasons(snapshot: Snapshot, flows: list[Record]) -> list[Finding]:
    rooted = grounded(snapshot)
    findings = []
    for address, entry in snapshot.entries.items():
        kind = entry.text("kind")
        if kind in {"decision", "parameter", "flow"}:
            reasons = entry.strings("because")
            raw = entry.value("because")
            if (not reasons or not is_known(raw)) and not foundational(snapshot, entry):
                findings.append(
                    Finding(Rule.KNOWN_REASON, address, "supply a known reason", field_path="because", snapshot=snapshot.context)
                )
        fields = fields_of(kind) if kind in KINDS else {}
        for field, form in fields.items():
            if form == "reason" and field in entry.data and address not in rooted:
                findings.append(
                    Finding(
                        Rule.ROOTED_REASON,
                        address,
                        "ground the reason chain in a pain or settled constitution decision",
                        field_path=field,
                        snapshot=snapshot.context,
                    )
                )
        if kind != "term" or not (entry.mapping("facts") or entry.mapping("states")) or address in rooted:
            continue
        consumers = {
            flow.address
            for flow in flows
            for _, link in walked(snapshot, flow, "flow", flow.address, flow.address)
            if link.target.startswith(f"{address}#")
        }
        if not consumers.intersection(rooted):
            findings.append(
                Finding(Rule.DATA_REASON, address, "justify modeled data through the term or consuming behavior", snapshot=snapshot.context)
            )
    return findings
