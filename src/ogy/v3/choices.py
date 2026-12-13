"""Unanswered pains and weak declared alternatives, without inferring business meaning."""

from __future__ import annotations

from itertools import combinations
from typing import TYPE_CHECKING

from ogy.v3.assignments import effective_answers, effective_content
from ogy.v3.candidates import candidate_options
from ogy.v3.links import Finding
from ogy.v3.model import KINDS, Record, Value, parse_fields, same_literal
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


def effects(option: Record) -> Value:
    return {
        "sets": thaw_value(option.sets()),
        "delegates": option.child("delegates").data,
        "defers": option.value("defers") if "defers" in option.data else [],
        "accepts": option.value("accepts") if "accepts" in option.data else [],
    }


def choice_hints(snapshot: Snapshot, address: str, entry: Record) -> list[Finding]:
    options = candidate_options(entry)
    if len(options) < 2 and not any(contains_fill(thaw_value(option.sets())) for option in options):
        text = "single option without a fill-in; provide alternatives" if options else "missing alternatives; provide options"
        return [Finding(Rule.MISSING_ALTERNATIVES, address, text, field_path="options", snapshot=snapshot.context)]
    findings = []
    for left, right in combinations(options, 2):
        if not left.sets() and not any(left.value(key) for key in ("delegates", "defers", "accepts") if key in left.data):
            continue
        if not same_literal(effects(left), effects(right)):
            continue
        pair = tuple(sorted((left.text("id"), right.text("id"))))
        subjects = tuple(f"{address}#options/{identity}" for identity in pair)
        findings.append(
            Finding(
                Rule.DUPLICATE_ALTERNATIVES,
                address,
                f"options {pair[0]} and {pair[1]} set identical content; provide distinct alternatives",
                addresses=subjects,
                field_path="options",
                occurrence=("options", *pair),
                snapshot=snapshot.context,
            )
        )
    return findings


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
