"""Calls owe handling for every eventual result, failure and silence."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from ogy.check.data import duration
from ogy.check.graph import destination
from ogy.effective.assignments import effective_answers
from ogy.effective.links import Finding, references
from ogy.entries.model import same_literal
from ogy.entries.rules import Rule

if TYPE_CHECKING:
    from ogy.entries.model import Record
    from ogy.storage.snapshot import Snapshot


def known_duration(snapshot: Snapshot, outcome: Record) -> bool:
    parameter = snapshot.entries.get(outcome.text("after"))
    return bool(parameter and parameter.text("kind") == "parameter" and duration(parameter))


def handles(snapshot: Snapshot, outcome: Record) -> bool:
    target = snapshot.subjects.get(destination(snapshot, outcome))
    return bool(target and target.text("does"))


def accepts_obligation(snapshot: Snapshot, step: Record, subject: str, kind: str, result: str, *, acceptance: Record) -> bool:
    if acceptance.text("call") != subject or not same_literal(acceptance.child("reviewed").data, step.data):
        return False
    for obligation in acceptance.records("obligations"):
        if obligation.text("kind") != kind or obligation.text("result") != result:
            continue
        if result in snapshot.completions(step.text("to")):
            if not same_literal(obligation.child("reviewed").data, snapshot.subjects[result].data):
                continue
        elif result not in {"failure", "silence", "results"}:
            continue
        return True
    return False


def call_finding(snapshot: Snapshot, step: Record, subject: str, kind: str, result: str, *, text: str) -> Finding:
    rule = {"handling": Rule.CALL_HANDLING, "description": Rule.CALL_DESCRIPTION, "timing": Rule.CALL_TIMING}[kind]
    recipient = snapshot.entries.get(step.text("to"))
    addresses = tuple(references([result, step.text("to")]))
    finding = Finding(
        rule, subject, text, addresses=addresses, obligation=kind, result=result, occurrence=(kind, result), snapshot=snapshot.context
    )
    if recipient is None or recipient.text("kind") not in {"actor", "flow"}:
        return finding
    evidence = sorted(
        {
            (answer.id, answer.decision)
            for answer in effective_answers(snapshot)
            for acceptance in answer.option.records("accepts")
            if accepts_obligation(snapshot, step, subject, kind, result, acceptance=acceptance)
        }
    )
    if evidence:
        return replace(finding, accepted_by=min(decision for _, decision in evidence), accepted_answers=tuple(evidence))
    return finding


def check_call(snapshot: Snapshot, step: Record, subject: str) -> list[Finding]:
    findings = []
    outcomes = step.records("outcomes")
    callee = step.text("to")
    results = snapshot.completions(callee)
    expected = results | {"failure", "silence"}
    for outcome in outcomes:
        findings.extend(
            Finding(
                Rule.FOREIGN_COVER,
                f"{subject.split('#', maxsplit=1)[0]}#outcomes/{step.text('id')}/{outcome.text('id')}",
                f"covers {cover} is not this call's completion, failure or silence",
                addresses=tuple(references(cover)),
                occurrence=("steps", step.text("id"), "outcomes", outcome.text("id"), "covers", index),
                snapshot=snapshot.context,
            )
            for index, cover in enumerate(outcome.strings("covers"))
            if cover not in expected
        )
    if not results:
        findings.append(
            call_finding(
                snapshot,
                step,
                subject,
                "description",
                "results",
                text=f"declare known results for {callee if isinstance(step.value('to'), str) else 'unknown'}; "
                "recipient alone leaves success handling owed",
            )
        )
    for result in sorted(expected):
        matching = [outcome for outcome in outcomes if result in outcome.strings("covers")]
        if not any(handles(snapshot, outcome) for outcome in matching):
            findings.append(
                call_finding(snapshot, step, subject, "handling", result, text=f"declare handling action and continuation for {result}")
            )
        if result in results and not snapshot.subjects[result].child("to").text("complete"):
            findings.append(
                call_finding(snapshot, step, subject, "description", result, text=f"declare known result description for {result}")
            )
    silence = [outcome for outcome in outcomes if "silence" in outcome.strings("covers")]
    if not any(known_duration(snapshot, outcome) for outcome in silence):
        findings.append(
            call_finding(
                snapshot,
                step,
                subject,
                "timing",
                "silence",
                text="supply a known silence duration; execution timeout does not time caller silence",
            )
        )
    return findings


def check_timers(snapshot: Snapshot, step: Record, subject: str) -> list[Finding]:
    outcomes = step.records("outcomes")
    findings = [
        Finding(
            Rule.TIMER_DURATION,
            f"{subject.split('#', maxsplit=1)[0]}#outcomes/{step.text('id')}/{outcome.text('id')}",
            "timer needs a known duration and unit",
            snapshot=snapshot.context,
        )
        for outcome in outcomes
        if "after" in outcome.data and not known_duration(snapshot, outcome)
    ]
    if step.flag("waits") and "to" not in step.data and not any(known_duration(snapshot, outcome) for outcome in outcomes):
        findings.append(Finding(Rule.WAIT_DURATION, subject, "wait needs a known duration", snapshot=snapshot.context))
    return findings
