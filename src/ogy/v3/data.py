"""Exact parameters and grounded supply for consumed facts."""

from __future__ import annotations

from math import isfinite
from typing import TYPE_CHECKING

from ogy.v3.links import Finding, walk
from ogy.v3.model import KINDS, Record
from ogy.v3.rules import Rule

if TYPE_CHECKING:
    from collections.abc import Iterator

    from ogy.v3.links import Link
    from ogy.v3.snapshot import Snapshot


def exact(value: object) -> bool:
    if isinstance(value, list):
        return bool(value) and all(exact(item) for item in value)
    if isinstance(value, float):
        return isfinite(value)
    if isinstance(value, str):
        return bool(value.strip()) and value != "unknown"
    return value is not None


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
        active = Record({key: value for key, value in entry.data.items() if key != "options"})
        yield from walk(active, kind, address, address)
        if kind == "decision" and "answer" in entry.data:
            for option in entry.records("options"):
                if option.text("id") == entry.child("answer").text("chose", ""):
                    yield from walk(
                        option.child("delegates"),
                        "Grant",
                        address,
                        f"{address}#options/{option.text('id')}",
                        occurrence=("options", option.text("id"), "delegates"),
                    )


def check_data(snapshot: Snapshot) -> list[Finding]:
    links = [link for _, link in active_links(snapshot) if not link.patch_target]
    consumers = {link.target for link in links}
    timers = {link.target for link in links if link.field_path.endswith(".after")}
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
            findings.append(Finding(Rule.PARAMETER_VALUE, address, "supply an exact value and unit"))
        if address not in consumers:
            findings.append(Finding(Rule.PARAMETER_CONSUMER, address, "declare a consumer", hint=True))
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
        if ".writes[" in link.field_path or link.field_path.startswith("writes["):
            supplied.add(link.target)
        elif ".reads[" in link.field_path or link.field_path.startswith("reads["):
            consumed.add(link.target)
    for fact in facts.values():
        consumed.update(fact.strings("reads"))
    while True:
        derived = {subject for subject, fact in facts.items() if fact.strings("reads") and set(fact.strings("reads")) <= supplied}
        if derived <= supplied:
            break
        supplied.update(derived)
    return [
        Finding(Rule.FACT_SUPPLY, subject, "supply a writer, outside provider or grounded derivation")
        for subject in sorted(consumed - supplied)
        if subject in facts
    ]
