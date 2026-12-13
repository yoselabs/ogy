"""Reason completeness and rooted justification for behavior and modeled data."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.graph import reachable
from ogy.v3.links import Finding, walk
from ogy.v3.model import COMMON, KINDS, SHAPES

if TYPE_CHECKING:
    from ogy.v3.model import Record
    from ogy.v3.snapshot import Snapshot


def foundational(snapshot: Snapshot, entry: Record) -> bool:
    return (
        entry.text("kind") == "decision" and f"area/{entry.text('area')}" == snapshot.context.constitution and "because" not in entry.data
    )


def grounded(snapshot: Snapshot) -> set[str]:
    roots = {
        address
        for address, entry in snapshot.entries.items()
        if entry.text("kind") == "pain"
        or (
            foundational(snapshot, entry)
            and "answer" in entry.data
            and entry.child("answer").text("chose", "") in {option.text("id") for option in entry.records("options")}
        )
    }
    reverse: dict[str, set[str]] = {}
    for address, entry in snapshot.entries.items():
        for reason in entry.strings("because"):
            if reason in snapshot.entries and snapshot.entries[reason].text("kind") in {"pain", "decision"}:
                reverse.setdefault(reason, set()).add(address)
    return reachable(roots, reverse)


def check_reasons(snapshot: Snapshot) -> list[Finding]:
    rooted = grounded(snapshot)
    findings = []
    for address, entry in snapshot.entries.items():
        kind = entry.text("kind")
        if kind in {"decision", "parameter", "flow"}:
            reasons = entry.strings("because")
            if (not reasons or "unknown" in reasons) and not foundational(snapshot, entry):
                findings.append(Finding("C4a", address, "supply a known reason", field_path="because"))
        fields = {**COMMON, **SHAPES.get(kind, {})} if kind in KINDS else {}
        for field, form in fields.items():
            if form == "reason" and field in entry.data and address not in rooted:
                findings.append(
                    Finding("C4b", address, "ground the reason chain in a pain or settled constitution decision", field_path=field)
                )
        if kind != "term" or not (entry.mapping("facts") or entry.mapping("states")) or address in rooted:
            continue
        consumers = {
            flow.address
            for flow in snapshot.flows()
            for _, link in walk(flow, "flow", flow.address, flow.address)
            if link.target.startswith(f"{address}#")
        }
        if not consumers.intersection(rooted):
            findings.append(Finding("C4c", address, "justify modeled data through the term or consuming behavior"))
    return findings
