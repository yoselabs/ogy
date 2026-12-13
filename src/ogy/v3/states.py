"""Lifecycle obligations are created by declared states and moves."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ogy.v3.graph import reachable, starts, step_graph
from ogy.v3.links import Finding
from ogy.v3.model import Unresolved
from ogy.v3.rules import Rule

if TYPE_CHECKING:
    from ogy.v3.model import Record
    from ogy.v3.snapshot import Snapshot


@dataclass(frozen=True)
class Movement:
    subject: str
    move: Record
    reachable: bool
    occurrence: tuple[str | int, ...] = ()


def movements(snapshot: Snapshot) -> list[Movement]:
    result = []
    for flow in snapshot.flows():
        reached = reachable(starts(snapshot, flow), step_graph(snapshot))
        for step in flow.records("steps"):
            for outcome in step.records("outcomes"):
                result.extend(
                    Movement(
                        f"{flow.address}#outcomes/{step.text('id')}/{outcome.text('id')}",
                        move,
                        f"{flow.address}#steps/{step.text('id')}" in reached,
                        ("steps", step.text("id"), "outcomes", outcome.text("id"), "moves", index),
                    )
                    for index, move in enumerate(outcome.records("moves"))
                )
    return result


def check_movement(movement: Movement, reached: set[str]) -> list[Finding]:
    findings = []
    sources = movement.move.strings("from")
    target = movement.move.text("to")
    raw = movement.move.value("from")
    unknown = isinstance(raw, list) and any(isinstance(item, Unresolved) for item in raw)
    if not sources or not target or unknown:
        findings.append(
            Finding(Rule.MOVE_STATES, movement.subject, "move needs known prior and target states", occurrence=movement.occurrence)
        )
    if any(source.split("#")[0] != target.split("#")[0] for source in sources):
        findings.append(
            Finding(Rule.MOVE_OWNER, movement.subject, "move states must have the same term owner", occurrence=movement.occurrence)
        )
    if not movement.reachable or not set(sources) & reached:
        findings.append(
            Finding(
                Rule.MOVE_REACHABILITY,
                movement.subject,
                "move is unreachable from flow start and initial state",
                occurrence=movement.occurrence,
            )
        )
    return findings


def check_term(term: Record, edges: dict[str, set[str]]) -> tuple[list[Finding], set[str]]:
    states = term.mapping("states")
    findings = []
    initial = {f"{term.address}#states/{key}" for key, state in states.items() if state.flag("initial")}
    if len(initial) != 1:
        findings.append(Finding(Rule.INITIAL_STATE, term.address, "declare exactly one unambiguous initial state"))
    reached = reachable(initial, edges)
    for key, state in states.items():
        subject = f"{term.address}#states/{key}"
        if not state.text("says"):
            findings.append(Finding(Rule.STATE_DESCRIPTION, subject, "describe the state"))
        if subject not in reached:
            findings.append(Finding(Rule.STATE_REACHABILITY, subject, "state is unreachable from initial state"))
        if state.flag("terminal") and edges.get(subject):
            findings.append(Finding(Rule.TERMINAL_MOVE, subject, "terminal state has an onward move"))
        if not state.flag("terminal") and not edges.get(subject):
            findings.append(Finding(Rule.NONTERMINAL_ACTION, subject, "nonterminal state needs an onward action"))
    return findings, reached


def check_states(snapshot: Snapshot) -> list[Finding]:
    moves = movements(snapshot)
    edges: dict[str, set[str]] = {}
    for movement in moves:
        if movement.reachable and movement.move.text("to"):
            for source in movement.move.strings("from"):
                edges.setdefault(source, set()).add(movement.move.text("to"))
    findings = []
    reached: set[str] = set()
    for term in snapshot.entries.values():
        if term.mapping("states"):
            local, states = check_term(term, edges)
            findings.extend(local)
            reached.update(states)
    for movement in moves:
        findings.extend(check_movement(movement, reached))
    return findings
