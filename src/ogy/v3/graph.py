"""Declared continuations and the dependency closure of a readiness claim."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.links import walk
lazy from ogy.v3.model import Record

if TYPE_CHECKING:
    from ogy.v3.snapshot import Snapshot


def first_step(flow: Record) -> str:
    steps = flow.records("steps")
    return f"{flow.address}#steps/{steps[0].text('id')}" if steps else "unknown"


def destination(snapshot: Snapshot, outcome: Record) -> str:
    target = outcome.child("to")
    if "step" in target.data:
        return target.text("step")
    if "flow" in target.data:
        flow = snapshot.entries.get(target.text("flow"))
        return first_step(flow) if flow else "unknown"
    return "unknown"


def step_graph(snapshot: Snapshot) -> dict[str, set[str]]:
    return {
        f"{flow.address}#steps/{step.text('id')}": {
            target for outcome in step.records("outcomes") if (target := destination(snapshot, outcome)) != "unknown"
        }
        for flow in snapshot.flows()
        for step in flow.records("steps")
    }


def reachable(roots: set[str], edges: dict[str, set[str]]) -> set[str]:
    seen: set[str] = set()
    pending = list(roots)
    while pending:
        current = pending.pop()
        if current not in seen:
            seen.add(current)
            pending.extend(edges.get(current, set()) - seen)
    return seen


def starts(snapshot: Snapshot, flow: Record) -> set[str]:
    edges = step_graph(snapshot)
    roots: set[str] = set()
    for caller in snapshot.flows():
        for step in caller.records("steps"):
            subject = f"{caller.address}#steps/{step.text('id')}"
            callee = snapshot.entries.get(step.text("to"))
            if callee and callee.text("kind") == "flow":
                edges[subject].add(first_step(callee))
            for outcome in step.records("outcomes"):
                edges[subject].add(f"{caller.address}#outcomes/{step.text('id')}/{outcome.text('id')}")
        for entry in caller.records("entries"):
            source = entry.text("source")
            target = entry.text("to", first_step(caller))
            if source not in snapshot.subjects or target.split("#")[0] != caller.address:
                continue
            if entry.text("kind") in {"start", "schedule"} or (entry.text("kind") == "event" and source.startswith("term/")):
                roots.add(target)
            elif entry.text("kind") == "event":
                edges.setdefault(source, set()).add(target)
        # Later interactions can resume a flow only after it has been initiated.
        interactions = {entry.text("to") for entry in caller.records("entries") if entry.text("kind") == "interaction"}
        for step in caller.records("steps"):
            edges[f"{caller.address}#steps/{step.text('id')}"].update(interactions)
    return {subject for subject in reachable(roots, edges) if subject.startswith(f"{flow.address}#steps/")}


def dependencies(snapshot: Snapshot, claimed: str) -> set[str]:
    edges: dict[str, set[str]] = {}
    for address, entry in snapshot.entries.items():
        for _, link in walk(entry, entry.text("kind"), address, address):
            target = link.target.split("#")[0]
            edges.setdefault(address, set()).add(target)
            if not link.implicit_area:
                edges.setdefault(target, set()).add(address)
    return reachable({claimed}, edges)
