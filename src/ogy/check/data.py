"""Exact parameters and grounded supply for consumed facts."""

from __future__ import annotations

from math import isfinite
from typing import TYPE_CHECKING

from ogy.effective.assignments import effective_answers
from ogy.effective.links import Finding, walked
from ogy.entries.directed_graph import derived_closure
from ogy.entries.model import KINDS, Record
from ogy.entries.rules import Rule
from ogy.entries.values import is_known

if TYPE_CHECKING:
    from collections.abc import Iterator

    from ogy.effective.links import Link
    from ogy.storage.snapshot import Snapshot


def exact(value: object) -> bool:
    if isinstance(value, list):
        return bool(value) and all(exact(item) for item in value)
    if isinstance(value, float):
        return isfinite(value)
    if isinstance(value, str):
        return bool(value.strip())
    return value is not None and is_known(value)


def duration(parameter: Record) -> bool:
    value = parameter.data.get("value")
    units = {"milliseconds", "seconds", "minutes", "hours", "days", "calendar days", "weeks", "months", "years"}
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and value > 0
        and (not isinstance(value, float) or isfinite(value))
        and parameter.text("unit") in units
    )


def active_links(snapshot: Snapshot) -> Iterator[tuple[str, Link]]:
    for address, entry in snapshot.entries.items():
        kind = entry.text("kind")
        if kind not in KINDS:
            continue
        yield from walked(snapshot, entry, kind, address, address, body=kind == "decision")
    for answer in effective_answers(snapshot):
        option = answer.option
        yield from walked(
            snapshot,
            option,
            "Grant",
            answer.decision,
            f"{answer.decision}#options/{option.text('id')}",
            occurrence=("options", option.text("id"), "delegates"),
            child="delegates",
        )


def check_data(snapshot: Snapshot) -> list[Finding]:
    links = [link for _, link in active_links(snapshot) if not link.patch_target]
    consumers = {link.target for link in links}
    timers = {link.target for link in links if link.role == "timer"}
    findings = []
    for address, entry in snapshot.entries.items():
        if entry.text("kind") != "parameter":
            continue
        value = entry.data.get("value")
        if (
            not exact(value)
            or not exact(entry.text("unit"))
            or (entry.text("unit") == "one of" and not isinstance(value, list))
            or (address in timers and not duration(entry))
        ):
            findings.append(Finding(Rule.PARAMETER_VALUE, address, "supply an exact value and unit", snapshot=snapshot.context))
        if address not in consumers:
            findings.append(Finding(Rule.PARAMETER_CONSUMER, address, "declare a consumer", snapshot=snapshot.context))
    findings.extend(check_supply(snapshot))
    return findings


def check_supply(snapshot: Snapshot) -> list[Finding]:
    facts = {subject: record for subject, record in snapshot.subjects.items() if "#facts/" in subject}
    supplied = {
        subject
        for subject, fact in facts.items()
        if not fact.strings("reads")
        and (provider := snapshot.entries.get(fact.text("source"))) is not None
        and provider.text("kind") == "actor"
    }
    consumed: set[str] = set()
    for _, link in active_links(snapshot):
        if "#facts/" not in link.target:
            continue
        if link.role == "write":
            supplied.add(link.target)
        elif link.role == "read":
            consumed.add(link.target)
    for fact in facts.values():
        consumed.update(fact.strings("reads"))
    supplied = derived_closure(supplied, {subject: set(fact.strings("reads")) for subject, fact in facts.items()})
    return [
        Finding(Rule.FACT_SUPPLY, subject, "supply a writer, outside provider or grounded derivation", snapshot=snapshot.context)
        for subject in sorted(consumed - supplied)
        if subject in facts
    ]
