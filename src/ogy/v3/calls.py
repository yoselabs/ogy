"""Calls owe handling for every eventual result, failure and silence."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.graph import destination
from ogy.v3.links import Finding

if TYPE_CHECKING:
    from ogy.v3.model import Record
    from ogy.v3.snapshot import Snapshot


def known_duration(snapshot: Snapshot, outcome: Record) -> bool:
    parameter = snapshot.entries.get(outcome.text("after"))
    return bool(
        parameter
        and parameter.text("kind") == "parameter"
        and isinstance(parameter.data.get("value"), (str, int, float))
        and not isinstance(parameter.data.get("value"), bool)
        and parameter.data.get("value") not in (None, "unknown", "")
        and parameter.text("unit") not in ("unknown", "")
    )


def handles(snapshot: Snapshot, outcome: Record) -> bool:
    target = snapshot.subjects.get(destination(snapshot, outcome))
    return bool(target and target.text("does") not in ("unknown", "") and target.text("who") not in ("unknown", ""))


def check_call(snapshot: Snapshot, step: Record, subject: str) -> list[Finding]:
    findings = []
    outcomes = step.records("outcomes")
    callee = step.text("to")
    results = snapshot.completions(callee)
    expected = results | {"failure", "silence"}
    for outcome in outcomes:
        findings.extend(
            Finding(
                "C1",
                f"{subject.split('#', maxsplit=1)[0]}#outcomes/{step.text('id')}/{outcome.text('id')}",
                f"covers {cover} is not this call's completion, failure or silence",
            )
            for cover in outcome.strings("covers")
            if cover not in expected
        )
    if not results:
        findings.append(Finding("C5d", subject, f"declare known results for {callee}; recipient alone leaves success handling owed"))
    for result in sorted(expected):
        matching = [outcome for outcome in outcomes if result in outcome.strings("covers")]
        if not any(handles(snapshot, outcome) for outcome in matching):
            findings.append(Finding("C5d", subject, f"declare handling action and continuation for {result}"))
        if result in results and snapshot.subjects[result].child("to").text("complete") in ("", "unknown"):
            findings.append(Finding("C5d", subject, f"declare known result description for {result}"))
    silence = [outcome for outcome in outcomes if "silence" in outcome.strings("covers")]
    if not any(known_duration(snapshot, outcome) for outcome in silence):
        findings.append(Finding("C5f", subject, "supply a known silence duration; execution timeout does not time caller silence"))
    return findings


def check_timers(snapshot: Snapshot, step: Record, subject: str) -> list[Finding]:
    outcomes = step.records("outcomes")
    findings = [
        Finding(
            "C5f",
            f"{subject.split('#', maxsplit=1)[0]}#outcomes/{step.text('id')}/{outcome.text('id')}",
            "timer needs a known duration and unit",
        )
        for outcome in outcomes
        if "after" in outcome.data and not known_duration(snapshot, outcome)
    ]
    if step.flag("waits") and "to" not in step.data and not any(known_duration(snapshot, outcome) for outcome in outcomes):
        findings.append(Finding("C5f", subject, "wait needs a known duration"))
    return findings
