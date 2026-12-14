"""Shared protected-meaning scenario setup and history assertions."""

from copy import deepcopy
from pathlib import Path

import pytest
from tests.v3_records import load_fixture

from ogy.v3.assignments import effective_answers
from ogy.v3.candidates import reviewed_history
from ogy.v3.checks import check
from ogy.v3.model import ApprovalClaim, EffectiveAnswer, Record, Value
from ogy.v3.records import record_data
from ogy.v3.transactions import preview_batch

DECISION = "decision/hold-policy"


def unrelated_edit_preserves_answers(snapshot):
    """ogy-leym: Compare history content and raw assent within each encoding."""
    history = deepcopy(snapshot.answers if snapshot.answers is not None else effective_answers(snapshot))
    inline = {
        address: (entry.has("answer"), deepcopy(record_data(entry).get("answer")))
        for address, entry in snapshot.entries.items()
        if entry.text("kind") == "decision"
    }
    result = preview_batch(snapshot, [{"address": "parameter/hold", "patch": {"says": "Shop hold duration."}}])
    assert result.snapshot is not None, result.findings
    assert result.snapshot.answers == history
    assert {
        address: (entry.has("answer"), record_data(entry).get("answer"))
        for address, entry in result.snapshot.entries.items()
        if entry.text("kind") == "decision"
    } == inline
    return result.snapshot


def shop():
    snapshot = load_fixture(Path("tests/fixtures/v3/pet-shop"))
    snapshot.entries["parameter/hold"].write("value", 5)
    snapshot.answers = (EffectiveAnswer("five", DECISION, snapshot.entries[DECISION].options()[1]),)
    return snapshot


def rejected(snapshot, batch, variant):
    before = deepcopy(snapshot)
    result = preview_batch(snapshot, batch)
    assert result.snapshot is None
    assert any(f.variant.value == variant for f in result.findings), result.findings
    assert snapshot == before
    for finding in result.findings:
        if finding.check == "R3":
            assert finding.category == "integrity"
            if finding.responsible_party == "owner":
                target = next(address for address in finding.addresses if address.startswith("decision/"))
                assert finding.next_action == f"ask: {target}"


@pytest.fixture
def self_approving_candidate():
    snapshot = shop()
    snapshot.answers = None
    decision = snapshot.entries[DECISION]
    long = record_data(decision.options()[1])
    decision.write("options", [long])
    decision.write("answer", {"chose": "long"})
    decision.write("proposal", {"chose": "long"})
    snapshot.approval_claims = (ApprovalClaim("parameter/hold", (("value",),)),)
    short: Value = {
        "id": "short",
        "sets": {
            "parameter/hold": {"value": 3},
            DECISION: {"options": [{"id": "long", "sets": {"parameter/hold": {"value": 3}}}]},
        },
    }
    return snapshot, long, short


def encoded_policy(snapshot, encoding):
    history = effective_answers(snapshot)
    if encoding != "inline":
        snapshot.answers = history
    if encoding == "explicit":
        for entry in snapshot.entries.values():
            if entry.text("kind") == "decision":
                entry.drop("answer")


def candidate_findings(snapshot, option, path):
    history = deepcopy(reviewed_history(snapshot))
    raw_answers = {
        address: ("answer" in record.data, record_data(record).get("answer"))
        for address, record in snapshot.entries.items()
        if record.text("kind") == "decision"
    }
    entry = snapshot.entries[DECISION]
    options = [*[record_data(item) for item in entry.options()], option]
    if path == "direct":
        entry.write("options", options)
        return snapshot, tuple(check(snapshot))
    result = preview_batch(snapshot, [{"address": DECISION, "patch": {"options": options}}])
    assert result.snapshot is not None, result.findings
    assert result.snapshot.answers == history
    assert {
        address: ("answer" in record.data, record_data(record).get("answer"))
        for address, record in result.snapshot.entries.items()
        if record.text("kind") == "decision"
    } == raw_answers
    return result.snapshot, result.findings


def claim_findings(findings):
    return {(f.variant.value, f.subject, f.field_path) for f in findings if f.check in {"R1", "C9d", "C10a"}}


def independent_answers(snapshot, encoding, *, mirror="long"):
    entry = snapshot.entries[DECISION]
    long: dict[str, Value] = {"id": "long", "sets": {"parameter/hold": {"value": 5}}}
    units: dict[str, Value] = {"id": "units", "sets": {"parameter/hold": {"unit": "calendar days"}}}
    entry.write("options", [long, units, {"id": "three", "sets": {"parameter/hold": {"value": 3}}}])
    entry.write("answer", {"chose": mirror})
    snapshot.answers = (EffectiveAnswer("five", DECISION, Record(long)), EffectiveAnswer("units", DECISION, Record(units)))
    if encoding == "explicit":
        entry.drop("answer")
    snapshot.approval_claims = ()
    return long, units


def pending_selection_has_no_missing_option_obligation(encoding, path, source, effective, clear_answer):
    """ogy-gl5x: Removing a pending choice's option creates no C1 obligation, including its inline mirror."""
    snapshot = shop()
    decision = snapshot.entries[DECISION]
    decision.write("answer", {"chose": "long"})
    history = (EffectiveAnswer("five", DECISION, decision.options()[1], effective=effective),)
    snapshot.answers = None
    setattr(snapshot, source, history)
    if encoding == "explicit":
        decision.drop("answer")
    other: Value = {"id": "other"}
    patch: dict[str, Value] = {"options": [other], "proposal": {"chose": "other"}}
    if clear_answer:
        patch["answer"] = None
    snapshot, findings = candidate_findings(snapshot, {"id": "candidate", "sets": {DECISION: patch}}, path)
    missing = [(f.variant.value, f.subject, f.field_path) for f in findings if f.variant.value == "C1.answer-option"]
    assert missing == ([("C1.answer-option", f"{DECISION}#options/candidate/{DECISION}", "answer.chose")] if effective else [])
    assert getattr(snapshot, source) == history
