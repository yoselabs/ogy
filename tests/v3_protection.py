"""Shared history-backed protected-meaning scenarios."""

from copy import deepcopy
from pathlib import Path

from tests.v3_records import load_fixture, record_answer

from ogy.effective.assignments import effective_answers
from ogy.entries.model import ApprovalClaim, Record, Value, record_data
from ogy.write.transactions import preview_batch

DECISION = "decision/hold-policy"


def shop():
    snapshot = load_fixture(Path("tests/fixtures/v3/pet-shop/entries"))
    snapshot.entries["parameter/hold"].write("value", 5)
    record_answer(snapshot, DECISION, "long", identity="five")
    return snapshot


def unrelated_edit_preserves_answers(snapshot):
    history = deepcopy(effective_answers(snapshot))
    result = preview_batch(snapshot, [{"address": "parameter/hold", "patch": {"says": "Shop hold duration."}}])
    assert result.snapshot is not None, result.findings
    assert effective_answers(result.snapshot) == history
    assert not any(entry.has("answer") for entry in result.snapshot.entries.values())
    return result.snapshot


def rejected(snapshot, batch, variant):
    before = deepcopy(snapshot)
    result = preview_batch(snapshot, batch)
    assert result.snapshot is None
    assert any(f.variant.value == variant for f in result.findings), result.findings
    assert snapshot == before


def encoded_policy(snapshot, encoding):
    if encoding == "explicit":
        snapshot.answers = effective_answers(snapshot)


def remote_policy(snapshot, *, pain="Remote holds need a duration."):
    remote, policy = "parameter/remote", "decision/remote-policy"
    snapshot.add(Record({"id": "remote", "kind": "parameter", "area": "shop", "because": [policy], "value": 5, "unit": "days"}))
    snapshot.add(Record({"id": "remote-problem", "kind": "pain", "area": "shop", "says": pain}))
    approved: dict[str, Value] = {"id": "long", "sets": {remote: {"value": 5}}}
    snapshot.add(
        Record(
            {
                "id": "remote-policy",
                "kind": "decision",
                "area": "shop",
                "because": ["pain/remote-problem"],
                "uses": [remote],
                "options": [approved],
            }
        )
    )
    long = record_data(next(option for option in snapshot.entries[DECISION].options() if option.text("id") == "long"))
    outer: dict[str, Value] = {
        "id": "outer",
        "sets": {
            remote: {"value": 3},
            policy: {"options": [{"id": "long", "sets": {remote: {"value": 3}}}]},
            DECISION: {"options": [long, {"id": "inner", "sets": {remote: {"value": 4}}}]},
        },
    }
    return approved, outer


def remote_approval_claims():
    return (ApprovalClaim("parameter/hold", (("value",),)), ApprovalClaim("parameter/remote", (("value",),)))
