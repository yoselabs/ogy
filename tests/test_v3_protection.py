"""Protected meaning rejects whole candidate batches (ogy-1w4a, ogy-dqfo)."""

from copy import deepcopy
from pathlib import Path

import pytest

from ogy.v3.assignments import effective_answers
from ogy.v3.inspections import binding_value, fingerprint
from ogy.v3.model import ApprovalClaim, EffectiveAnswer, Value
from ogy.v3.readiness import Readiness
from ogy.v3.records import record_data
from ogy.v3.snapshot import load
from ogy.v3.transactions import preview_batch

DECISION = "decision/hold-policy"


def shop():
    snapshot = load(Path("tests/fixtures/v3/pet-shop"))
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


@pytest.mark.parametrize("pending_answer", [False, True])
def test_proposed_three_preserves_five_and_direct_replacement_fails(pending_answer):
    snapshot = shop()
    if pending_answer:
        assert snapshot.answers is not None
        snapshot.answers += (EffectiveAnswer("three", DECISION, snapshot.entries[DECISION].options()[0], effective=False),)
    pending = preview_batch(snapshot, [{"address": DECISION, "patch": {"proposal": {"chose": "short"}}}])
    assert pending.snapshot is not None
    assert binding_value(pending.snapshot, "parameter/hold", ("value",)) == 5
    rejected(snapshot, [{"address": "parameter/hold", "patch": {"value": 3}}], "R3.protected-meaning")


@pytest.mark.parametrize("field", ["answers", "claims", "receipt", "authority"])
def test_ordinary_batch_refuses_removed_approval_inputs(field):
    """ogy-dqfo: Removed approval inputs cannot turn an ordinary batch into an answer."""
    rejected(shop(), {"members": [], field: []}, "R1.batch-shape")


@pytest.mark.parametrize(
    "patch",
    [
        {"answer": {"chose": "short"}},
        {"options": [{"id": "long", "sets": {"parameter/hold": {"value": 4}}}]},
        {"options": []},
    ],
)
def test_raw_assent_and_chosen_option_history_edits_fail(patch):
    snapshot = shop()
    variant = "R3.assent" if "answer" in patch else "R3.protected-history"
    rejected(snapshot, [{"address": DECISION, "patch": patch}], variant)


def test_new_option_and_unrelated_field_leave_history_intact():
    snapshot = shop()
    options: list[Value] = [record_data(option) for option in snapshot.entries[DECISION].options()]
    assert isinstance(options, list)
    options.append({"id": "new", "sets": {"parameter/hold": {"value": 7}}})
    result = preview_batch(
        snapshot,
        [{"address": DECISION, "patch": {"options": options}}, {"address": "parameter/hold", "patch": {"says": "Shop hold duration."}}],
    )
    assert result.snapshot is not None


@pytest.mark.parametrize("patch", [{"value": None}, {"value": True}, {"unit": "hours"}])
def test_protected_fields_include_removals_and_typed_values(patch):
    rejected(shop(), [{"address": "parameter/hold", "patch": patch}], "R3.protected-meaning")


def test_removed_identity_cannot_return_and_repair_is_structural():
    snapshot = shop()
    snapshot.reserved_ids = frozenset({"Former"})
    result = preview_batch(snapshot, [{"address": "pain/former", "create": {"area": "shop"}}])
    assert result.snapshot is None
    finding = next(f for f in result.findings if f.check == "R3")
    assert finding.variant.value == "R3.protection-record"
    assert finding.responsible_party == "agent"
    assert not finding.next_action.startswith("ask:")
    assert preview_batch(snapshot, [{"address": "pain/new", "create": {"area": "shop"}}]).snapshot is not None


def test_raw_earlier_answer_cannot_be_erased():
    snapshot = shop()
    snapshot.entries[DECISION].write("answer", {"chose": "long"})
    rejected(snapshot, [{"address": DECISION, "patch": {"answer": None}}], "R3.protected-history")


def test_each_rewritten_historical_option_has_a_distinct_identity():
    snapshot = shop()
    previous = snapshot.entries[DECISION].options()[0]
    assert snapshot.answers is not None
    snapshot.answers += (EffectiveAnswer("pending", DECISION, previous, effective=False),)
    options: list[Value] = [{**record_data(option), "label": "Rewritten."} for option in snapshot.entries[DECISION].options()]
    result = preview_batch(snapshot, [{"address": DECISION, "patch": {"options": options}}])
    findings = [finding for finding in result.findings if finding.variant.value == "R3.protected-history"]
    assert result.snapshot is None
    assert len(findings) == len({finding.identity for finding in findings}) == 2
    assert {finding.field_path for finding in findings} == {"options/short", "options/long"}


def test_later_option_cannot_activate_dangling_raw_answer():
    snapshot = shop()
    snapshot.answers = None
    snapshot.entries[DECISION].write("answer", {"chose": "later"})
    options: list[Value] = [
        *(record_data(option) for option in snapshot.entries[DECISION].options()),
        {"id": "later", "sets": {"parameter/hold": {"value": 2}}},
    ]
    rejected(
        snapshot,
        {
            "members": [{"address": DECISION, "patch": {"options": options}}],
            "inspection": {"targets": [{"address": DECISION, "seen": fingerprint(record_data(snapshot.entries[DECISION]))}]},
        },
        "R3.assent",
    )


@pytest.mark.parametrize("value,replacement", [(0.0, -0.0), (-0.0, 0.0)])
def test_fingerprint_changing_chosen_option_is_refused(value, replacement):
    """ogy-dqfo S: An inspected signed-zero rewrite cannot change approved meaning."""
    snapshot = shop()
    snapshot.answers = None
    decision = snapshot.entries[DECISION]
    option = record_data(decision.options()[1])
    option["sets"] = {"parameter/hold": {"value": value, "unit": "calendar days"}}
    decision.write("options", [option])
    decision.write("answer", {"chose": "long"})
    snapshot.entries["parameter/hold"].write("value", value)
    changed: Value = {**option, "sets": {"parameter/hold": {"value": replacement, "unit": "calendar days"}}}
    before = fingerprint(binding_value(snapshot, DECISION))
    result = preview_batch(
        snapshot,
        {
            "members": [{"address": DECISION, "patch": {"options": [changed]}}],
            "inspection": {"targets": [{"address": DECISION, "seen": fingerprint(record_data(decision))}]},
        },
    )
    assert result.snapshot is None, (before, fingerprint(binding_value(result.snapshot, DECISION)))
    assert any(f.check == "R3" for f in result.findings)
    assert fingerprint(binding_value(snapshot, DECISION)) == before


@pytest.mark.parametrize("answers", ["inline", "explicit", "empty"])
def test_projected_option_cannot_approve_its_own_replacement(answers):
    """ogy-dqfo A: A projected three-day option cannot rewrite its five-day approval."""
    snapshot = shop()
    snapshot.answers = None
    decision = snapshot.entries[DECISION]
    long = record_data(decision.options()[1])
    decision.write("options", [long])
    decision.write("answer", {"chose": "long"})
    decision.write("proposal", {"chose": "long"})
    if answers != "inline":
        snapshot.answers = effective_answers(snapshot) if answers == "explicit" else ()
    snapshot.approval_claims = (ApprovalClaim("parameter/hold", (("value",),)),)
    short: Value = {
        "id": "short",
        "sets": {
            "parameter/hold": {"value": 3},
            DECISION: {"options": [{"id": "long", "sets": {"parameter/hold": {"value": 3}}}]},
        },
    }
    preview = preview_batch(
        snapshot,
        {
            "members": [{"address": DECISION, "patch": {"options": [long, short]}}],
            "inspection": {"targets": [{"address": DECISION, "seen": fingerprint(record_data(decision))}]},
        },
    )
    assert preview.snapshot is not None, preview.findings
    readiness = Readiness(preview.snapshot, "flow/launch", preview.findings)
    assert readiness.exit_code == 1, readiness.render()
    assert readiness.result("approval") == "blocked"
    assert any(f.check == "C10a" for f in preview.findings)
    if answers == "empty":
        assert preview.snapshot.answers == ()
    else:
        assert binding_value(preview.snapshot, "parameter/hold", ("value",)) == 5
