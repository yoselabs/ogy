"""Declared continuations and the dependency closure of a readiness claim."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.assignments import live_decision_references
from ogy.v3.directed_graph import path_witnesses, reachable
from ogy.v3.links import walked
lazy from ogy.v3.model import Record

if TYPE_CHECKING:
    from collections.abc import Iterator

    from ogy.v3.reference_walk import Link
    from ogy.v3.snapshot import Snapshot


def first_step(flow: Record) -> str:
    steps = flow.records("steps")
    return f"{flow.address}#steps/{steps[0].text('id')}" if steps else ""


def destination(snapshot: Snapshot, outcome: Record) -> str:
    target = outcome.child("to")
    if "step" in target.data:
        return target.text("step")
    if "flow" in target.data:
        flow = snapshot.entries.get(target.text("flow"))
        return first_step(flow) if flow else ""
    return ""


def step_graph(snapshot: Snapshot, flows: list[Record] | None = None) -> dict[str, set[str]]:
    return {
        f"{flow.address}#steps/{step.text('id')}": {
            target for outcome in step.records("outcomes") if (target := destination(snapshot, outcome))
        }
        for flow in (snapshot.flows() if flows is None else flows)
        for step in flow.records("steps")
    }


def starts(snapshot: Snapshot, flows: list[Record], continuations: dict[str, set[str]]) -> dict[str, set[str]]:
    edges = {subject: set(targets) for subject, targets in continuations.items()}
    roots: set[str] = set()
    for caller in flows:
        for step in caller.records("steps"):
            subject = f"{caller.address}#steps/{step.text('id')}"
            callee = snapshot.entries.get(step.text("to"))
            if callee and callee.text("kind") == "flow" and first_step(callee):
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
        interactions = {entry.text("to") for entry in caller.records("entries") if entry.text("kind") == "interaction" and entry.text("to")}
        for step in caller.records("steps"):
            edges[f"{caller.address}#steps/{step.text('id')}"].update(interactions)
    return by_flow(reachable(roots, edges), flows)


def by_flow(subjects: set[str], flows: list[Record]) -> dict[str, set[str]]:
    """Each flow's own steps among `subjects`: a flow owns every step whose subject starts with its address and `#steps/`."""
    result: dict[str, set[str]] = {flow.address: set() for flow in flows}
    for subject in subjects:
        cut = subject.find("#steps/")
        while cut != -1:
            if subject[:cut] in result:
                result[subject[:cut]].add(subject)
            cut = subject.find("#steps/", cut + 1)
    return result


def dependencies(snapshot: Snapshot, claimed: str) -> set[str]:
    return set(dependency_paths(snapshot, claimed))


def live_references(snapshot: Snapshot) -> Iterator[tuple[str, str, Link]]:
    """Every live (owner, subject, link): ordinary entries plus decisions as their answers leave them."""
    for address, entry in snapshot.entries.items():
        if entry.text("kind") != "decision":
            yield from ((address, subject, link) for subject, link in walked(snapshot, entry, entry.text("kind"), address, address))
    yield from live_decision_references(snapshot)


def dependency_graph(snapshot: Snapshot) -> dict[str, set[str]]:
    """Qualified containment, reference and eventual call-result edges of the closure."""
    edges: dict[str, set[str]] = {}
    for subject in snapshot.subjects:
        owner = subject.split("#")[0]
        if subject != owner:
            edges.setdefault(owner, set()).add(subject)
            edges.setdefault(subject, set()).add(owner)
    for address, subject, link in live_references(snapshot):
        edges.setdefault(address, set()).add(subject)
        edges.setdefault(subject, set()).add(link.target)
        target_owner = link.target.split("#")[0]
        if target_owner != link.target:
            edges.setdefault(link.target, set()).add(target_owner)
            edges.setdefault(target_owner, set()).add(link.target)
        if not link.implicit_area:
            edges.setdefault(link.target, set()).add(subject)
            edges.setdefault(subject, set()).add(address)
    for address, entry in snapshot.entries.items():
        for step in entry.records("steps"):
            subject = f"{address}#steps/{step.text('id')}"
            edges.setdefault(subject, set()).update(snapshot.completions(step.text("to")))
    return edges


def dependency_paths(snapshot: Snapshot, claimed: str) -> dict[str, tuple[str, ...]]:
    """Explain the closure with real-edge paths, preferring qualified subjects on ties."""
    return path_witnesses({claimed}, dependency_graph(snapshot), key=lambda address: ("#" not in address, address))
