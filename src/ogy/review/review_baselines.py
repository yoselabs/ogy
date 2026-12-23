"""One baseline display: call consequences and the remaining exact target fields."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.check.flows import mode
from ogy.check.readiness import exact
from ogy.entries.records import record_data
from ogy.events.history_keys import address_key
from ogy.review.inspections import binding_value

if TYPE_CHECKING:
    from ogy.entries.model import Record, Value
    from ogy.storage.snapshot import Snapshot


def is_call(step: Record) -> bool:
    return step.has("to") or mode(step) == "call"


def call_lines(snapshot: Snapshot, targets: set[str]) -> tuple[str, ...]:
    lines = []
    for address, entry in sorted(snapshot.entries.items()):
        if entry.text("kind") != "flow":
            continue
        for step in entry.records("steps"):
            subject = f"{address}#steps/{step.text('id')}"
            if address not in targets and subject not in targets:
                continue
            if is_call(step):
                callee = step.text("to")
                recipient = callee if address_key(callee) else exact(step.value("to"))
                lines.append(f"{subject}: call -> {recipient}; waits={exact(step.value('waits'))}")
                lines.append("Call or transfer?")
                context = {key: value for key, value in record_data(step).items() if key not in {"to", "waits", "outcomes"}}
                lines.append(f"Call context: {exact(context)}")
                outcomes = step.value("outcomes")
                if not isinstance(outcomes, list) or not outcomes or len(step.records("outcomes")) != len(outcomes):
                    lines.append(f"Outcomes: {exact(outcomes)}")
                for outcome in step.records("outcomes"):
                    detail = {key: value for key, value in record_data(outcome).items() if key not in {"to", "writes"}}
                    lines.append(
                        f"{'Handling' if outcome.strings('covers') or outcome.has('after') else 'Immediate'}: "
                        f"{address}#outcomes/{step.text('id')}/{outcome.text('id')} -> {exact(outcome.value('to'))}"
                        + (f"; writes={exact(outcome.value('writes'))}" if outcome.has("writes") else "")
                        + f"; details={exact(detail)}"
                    )
                results = sorted(snapshot.completions(callee))
                for result in results:
                    outcome = snapshot.subjects[result]
                    detail = {key: value for key, value in record_data(outcome).items() if key != "to"}
                    lines.append(f"Eventual: {result} -> {exact(outcome.value('to'))}; details={exact(detail)}")
                if not results:
                    lines.append("Eventual: unknown (recipient alone does not declare a result)")
            for outcome in step.records("outcomes"):
                transfer = outcome.child("to").text("flow")
                if transfer:
                    recipient = transfer if address_key(transfer) else exact(outcome.child("to").value("flow"))
                    lines.append(f"{subject}/{outcome.text('id')}: transfer -> {recipient}")
                    lines.append("Call or transfer?")
    return tuple(lines)


def covered_subjects(snapshot: Snapshot, targets: set[str]) -> set[str]:
    """These subjects are printed in full by the call display, so do not repeat them as raw targets."""
    covered = set()
    for entry in snapshot.flows():
        for step in entry.records("steps"):
            subject = f"{entry.address}#steps/{step.text('id')}"
            if is_call(step) and (entry.address in targets or subject in targets):
                covered.add(subject)
                covered.update(f"{entry.address}#outcomes/{step.text('id')}/{outcome.text('id')}" for outcome in step.records("outcomes"))
                covered.update(snapshot.completions(step.text("to")))
    return covered


def remaining_fields(target: str, value: Value, covered: set[str]) -> Value:
    if not isinstance(value, dict) or not isinstance(value.get("steps"), list):
        return value
    steps: list[Value] = []
    for step in value["steps"]:
        if not isinstance(step, dict):
            steps.append(step)
            continue
        subject = f"{target}#steps/{step.get('id')}"
        if subject in covered:
            continue
        outcomes = step.get("outcomes")
        if isinstance(outcomes, list):
            outcomes = [
                outcome
                for outcome in outcomes
                if not isinstance(outcome, dict) or f"{target}#outcomes/{step.get('id')}/{outcome.get('id')}" not in covered
            ]
            steps.append({**step, "outcomes": outcomes})
        else:
            steps.append(step)
    fields = {key: item for key, item in value.items() if key != "steps"}
    return {**fields, "steps": steps} if steps or not value["steps"] else fields


def order_lines(target: str, value: Value, covered: set[str]) -> list[str]:
    """Keep authored ordering visible when a whole flow's parts are printed separately."""
    if not isinstance(value, dict) or not isinstance(value.get("steps"), list):
        return []
    steps = value["steps"]
    identities = [step.get("id") if isinstance(step, dict) else step for step in steps]
    lines = [f"Step order of {target}: {exact(identities)}"]
    for step in steps:
        if not isinstance(step, dict) or not isinstance(step.get("outcomes"), list):
            continue
        outcomes = step["outcomes"]
        if any(isinstance(outcome, dict) and f"{target}#outcomes/{step.get('id')}/{outcome.get('id')}" in covered for outcome in outcomes):
            identities = [outcome.get("id") if isinstance(outcome, dict) else outcome for outcome in outcomes]
            lines.append(f"Outcome order of {target}#steps/{step.get('id')}: {exact(identities)}")
    return lines


def baseline_lines(snapshot: Snapshot, targets: set[str], *, switching: bool = False, calls: tuple[str, ...] | None = None) -> list[str]:
    """`calls`: the call display already built for these targets of this snapshot, so it is not built twice."""
    calls = call_lines(snapshot, targets) if calls is None else calls
    covered = covered_subjects(snapshot, targets)
    wording = "switches restore displaced paths; independent fields stay unchanged" if switching else "omitted fields stay unchanged"
    lines = [f"  Baselines (effective; {wording}):" + ("" if targets else " none")]
    lines.extend(f"    {line}" for line in calls)
    for target in sorted(targets - covered):
        # A whole entry already contains its nested subjects.
        if "#" in target and target.partition("#")[0] in targets:
            continue
        value = binding_value(snapshot, target)
        remaining = remaining_fields(target, value, covered)
        if remaining != value:
            lines.extend(f"    {line}" for line in order_lines(target, value, covered))
        label = f"Remaining fields of {target}" if remaining != value else target
        lines.append(f"    {label}: {exact(remaining)}")
    return lines
