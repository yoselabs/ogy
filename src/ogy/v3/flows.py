"""Structure, selection and continuation obligations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ogy.v3.calls import check_call, check_timers, known_duration
from ogy.v3.directed_graph import reachable
from ogy.v3.graph import starts, step_graph
from ogy.v3.links import Finding
from ogy.v3.model import Unresolved
from ogy.v3.rules import Rule
from ogy.v3.values import is_known

if TYPE_CHECKING:
    from ogy.v3.model import Record
    from ogy.v3.snapshot import Snapshot


def escaping(snapshot: Snapshot, edges: dict[str, set[str]]) -> set[str]:
    exits = {
        subject
        for subject, record in snapshot.subjects.items()
        if "#steps/" in subject
        and any("complete" in outcome.child("to").data or known_duration(snapshot, outcome) for outcome in record.records("outcomes"))
    }
    reverse: dict[str, set[str]] = {}
    for subject, targets in edges.items():
        for target in targets:
            reverse.setdefault(target, set()).add(subject)
    return reachable(exits, reverse)


@dataclass(frozen=True)
class FlowAnalysis:
    """Derived flow facts owned by one check of one snapshot state."""

    flows: list[Record]
    starts: dict[str, set[str]]
    escaping: set[str]

    @classmethod
    def build(cls, snapshot: Snapshot) -> FlowAnalysis:
        flows = snapshot.flows()
        edges = step_graph(snapshot, flows)
        return cls(flows, starts(snapshot, flows, edges), escaping(snapshot, edges))


def mode(step: Record) -> str | Unresolved:
    if "mode" in step.data:
        selected = step.value("mode")
        return selected if isinstance(selected, str) else Unresolved.UNKNOWN
    if "to" in step.data:
        return "call"
    outcomes = [outcome for outcome in step.records("outcomes") if "after" not in outcome.data]
    return "automatic" if len(outcomes) == 1 and "when" not in outcomes[0].data else Unresolved.MISSING


def check_selection(snapshot: Snapshot, step: Record, subject: str) -> list[Finding]:
    findings = []
    selected = mode(step)
    if not is_known(selected) or not selected:
        findings.append(Finding(Rule.SELECTION_MODE, subject, "declare how outcomes are selected", snapshot=snapshot.context))
    if "to" in step.data and selected != "call":
        findings.append(Finding(Rule.CALL_SELECTION, subject, "a recipient requires call selection", snapshot=snapshot.context))
    outcomes = [outcome for outcome in step.records("outcomes") if "after" not in outcome.data]
    if selected == "automatic" and outcomes:
        fallback = [index for index, outcome in enumerate(outcomes) if "when" not in outcome.data]
        if fallback != [len(outcomes) - 1]:
            findings.append(
                Finding(
                    Rule.AUTOMATIC_FALLBACK,
                    subject,
                    "automatic selection needs exactly one final unconditional fallback",
                    snapshot=snapshot.context,
                )
            )
    findings.extend(
        Finding(
            Rule.GUARD_DESCRIPTION,
            subject,
            f"explain guard on outcome {outcome.text('id')}",
            occurrence=("steps", step.text("id"), "outcomes", outcome.text("id"), "when", "text"),
            snapshot=snapshot.context,
        )
        for outcome in step.records("outcomes")
        if "when" in outcome.data and not outcome.child("when").text("text")
    )
    return findings


def check_outcome(snapshot: Snapshot, step: Record, outcome: Record, local: str) -> list[Finding]:
    findings = []
    target = outcome.child("to")
    if not outcome.text("label"):
        findings.append(Finding(Rule.OUTCOME_DESCRIPTION, local, "describe the outcome", snapshot=snapshot.context))
    if outcome.strings("covers") and "to" not in step.data and mode(step) != "call":
        findings.append(Finding(Rule.COVER_CALL, local, "result coverage must belong to a call", snapshot=snapshot.context))
    if (
        not target.data
        or "actor" in target.data
        or "decision" in target.data
        or not is_known(target.data)
        or any(value == "" for value in target.data.values())
    ):
        findings.append(
            Finding(
                Rule.OUTCOME_DESTINATION,
                local,
                "declare onward handling; unknown destination or bare delivery leaves work owed",
                snapshot=snapshot.context,
            )
        )
    return findings


def check_flow(snapshot: Snapshot, flow: Record, analysis: FlowAnalysis) -> list[Finding]:
    findings = []
    steps = flow.records("steps")
    # Starts include every locally reachable step: continuation edges are a
    # subset of the initiation graph, so another per-flow traversal adds none.
    reached = analysis.starts[flow.address]
    if not steps or not reached:
        findings.append(Finding(Rule.FLOW_START, flow.address, "declare steps and an external or caller start", snapshot=snapshot.context))
    if not flow.text("says"):
        findings.append(Finding(Rule.FLOW_DESCRIPTION, flow.address, "describe the flow result", snapshot=snapshot.context))
    for step in steps:
        subject = f"{flow.address}#steps/{step.text('id')}"
        if subject not in reached:
            findings.append(
                Finding(Rule.STEP_REACHABILITY, subject, "step and its results are unreachable from a start", snapshot=snapshot.context)
            )
        if not step.text("who") or not step.text("does"):
            findings.append(Finding(Rule.STEP_ACTION, subject, "declare performer and action", snapshot=snapshot.context))
        if not step.records("outcomes"):
            findings.append(Finding(Rule.STEP_OUTCOMES, subject, "declare an explicit outcome and destination", snapshot=snapshot.context))
        elif subject not in analysis.escaping:
            findings.append(
                Finding(
                    Rule.STEP_ESCAPE,
                    subject,
                    "closed continuation has no completion or designed continuing responsibility",
                    snapshot=snapshot.context,
                )
            )
        findings.extend(check_selection(snapshot, step, subject))
        findings.extend(check_timers(snapshot, step, subject))
        if "to" in step.data or mode(step) == "call":
            findings.extend(check_call(snapshot, step, subject))
            if not step.flag("waits") and not any(
                not outcome.strings("covers") and "after" not in outcome.data for outcome in step.records("outcomes")
            ):
                findings.append(
                    Finding(Rule.DETACHED_CONTINUATION, subject, "detached call needs an immediate continuation", snapshot=snapshot.context)
                )
        for outcome in step.records("outcomes"):
            local = f"{flow.address}#outcomes/{step.text('id')}/{outcome.text('id')}"
            findings.extend(check_outcome(snapshot, step, outcome, local))
    return findings
