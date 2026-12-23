"""One check owns flow analysis; a later check sees edits (ogy-ry5c)."""

from collections import Counter
from functools import wraps
from pathlib import Path
lazy from collections.abc import Callable

import pytest
from tests.v3_records import load_fixture

from ogy.check import checks, flows, graph, states
from ogy.check.checks import plain_check
from ogy.entries.model import Record
from ogy.entries.records import record_data
from ogy.entries.rules import Rule
from ogy.storage.snapshot import Snapshot
lazy from ogy.effective.links import Finding


def counted[**P, T](function: Callable[P, T], counts: Counter[str], name: str) -> Callable[P, T]:
    @wraps(function)
    def call(*args: P.args, **kwargs: P.kwargs) -> T:
        counts[name] += 1
        return function(*args, **kwargs)

    return call


def grown_shop() -> Snapshot:
    snapshot = load_fixture(Path("tests/fixtures/v3/pet-shop/entries"))
    original = snapshot.flows()[0]
    for index in range(4):
        data = record_data(original)
        data["id"] = f"extra-{index}"
        flow = Record(data)
        for entry in flow.records("entries"):
            entry.write("to", entry.text("to").replace(original.address, flow.address))
        for step in flow.records("steps"):
            for outcome in step.records("outcomes"):
                target = outcome.child("to")
                if "step" in target.data:
                    target.write("step", target.text("step").replace(original.address, flow.address))
        snapshot.add(flow)
    return snapshot


@pytest.mark.parametrize("projected", [False, True])
def test_flow_analysis_computed_once_per_check(monkeypatch: pytest.MonkeyPatch, projected: bool) -> None:
    snapshot = grown_shop()
    run = checks.check if projected else checks.plain_check
    expected = run(snapshot)
    counts: Counter[str] = Counter()
    for name in ("starts", "step_graph"):
        original = getattr(graph, name)
        wrapped = counted(original, counts, name)
        for module in (graph, flows, states):
            if getattr(module, name, None) is original:
                monkeypatch.setattr(module, name, wrapped)
    monkeypatch.setattr(Snapshot, "flows", counted(Snapshot.flows, counts, "flows"))
    monkeypatch.setattr(graph, "reachable", counted(graph.reachable, counts, "starts_reachable"))
    monkeypatch.setattr(flows, "reachable", counted(flows.reachable, counts, "escape_reachable"))
    monkeypatch.setattr(flows, "escaping", counted(flows.escaping, counts, "escaping"))
    checked = 0

    def check_state(state: Snapshot, *, stored: bool = False, inherited: Snapshot | None = None) -> list[Finding]:
        nonlocal checked
        counts.clear()
        findings = plain_check(state, stored=stored, inherited=inherited)
        assert counts == {"starts": 1, "step_graph": 1, "flows": 1, "starts_reachable": 1, "escape_reachable": 1, "escaping": 1}
        checked += 1
        return findings

    monkeypatch.setattr(checks, "plain_check", check_state)
    assert (checks.check(snapshot) if projected else checks.plain_check(snapshot)) == expected
    assert checked > 1 if projected else checked == 1


def test_later_check_observes_in_place_flow_edits() -> None:
    snapshot = grown_shop()
    before = plain_check(snapshot)
    assert not any(finding.variant in {Rule.FLOW_START, Rule.STEP_REACHABILITY, Rule.STEP_ESCAPE} for finding in before)
    flow = snapshot.entries["flow/launch"]
    flow.write("entries", [])
    wait = flow.records("steps")[1]
    for outcome in wait.records("outcomes"):
        outcome.write("to", {"step": "flow/launch#steps/reserve"})
        outcome.drop("after")
    after = plain_check(snapshot)
    assert {Rule.FLOW_START, Rule.STEP_REACHABILITY, Rule.STEP_ESCAPE, Rule.MOVE_REACHABILITY} <= {
        finding.variant for finding in after if finding.subject.startswith("flow/launch")
    }
    assert after == plain_check(Snapshot(entries=dict(snapshot.entries), context=snapshot.context, history=snapshot.history))
    snapshot.entries.pop("flow/launch")
    removed = plain_check(snapshot)
    assert not any(finding.subject.startswith("flow/launch") for finding in removed)
