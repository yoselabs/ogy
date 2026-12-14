"""Unanswered pains and weak declared alternatives, without inferring business meaning."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.assignments import effective_answers, effective_content
from ogy.v3.candidates import candidate_options
from ogy.v3.links import Finding
from ogy.v3.model import KINDS, Record, Value, parse_fields
from ogy.v3.records import thaw_value
from ogy.v3.rules import Rule
from ogy.v3.values import FillValue

if TYPE_CHECKING:
    from ogy.v3.snapshot import Snapshot


def contains_fill(value: Value) -> bool:
    if isinstance(value, FillValue):
        return True
    if isinstance(value, dict):
        return any(contains_fill(item) for item in value.values())
    if isinstance(value, list):
        return any(contains_fill(item) for item in value)
    return False


def choice_hints(snapshot: Snapshot, address: str, entry: Record) -> list[Finding]:
    options = candidate_options(entry)
    if len(options) < 2 and not any(contains_fill(thaw_value(option.sets())) for option in options):
        text = "single option without a fill-in; provide alternatives" if options else "missing alternatives; provide options"
        return [Finding(Rule.MISSING_ALTERNATIVES, address, text, field_path="options", snapshot=snapshot.context)]
    return []


def check_choices(snapshot: Snapshot) -> list[Finding]:
    findings = []
    responded = {target for answer in effective_answers(snapshot) for target in answer.option.strings("defers")}
    for address, entry in snapshot.entries.items():
        kind = entry.text("kind")
        if kind not in KINDS:
            continue
        content = effective_content(snapshot, address)
        if isinstance(content, dict):
            active = Record(parse_fields(content, kind))
            responded.update(target for target in active.strings("because") if target != address)
            if kind == "decision":
                responded.update(active.strings("applies_to"))
        if kind == "decision":
            findings.extend(choice_hints(snapshot, address, entry))
    findings.extend(
        Finding(
            Rule.UNANSWERED_PAIN,
            address,
            "link a response, proposal or explicit deferral",
            field_path="response",
            snapshot=snapshot.context,
        )
        for address, entry in snapshot.entries.items()
        if entry.text("kind") == "pain" and address not in responded
    )
    return findings
