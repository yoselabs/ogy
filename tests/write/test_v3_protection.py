"""Ordinary candidate writes preserve history-backed approved meaning."""

from copy import deepcopy
from typing import cast

import any_yaml
import pytest
from tests.v3_protection import DECISION, rejected, shop, unrelated_edit_preserves_answers
from tests.v3_records import record_answer

from ogy.effective.assignments import effective_answers, prescriptions
from ogy.effective.candidates import option_snapshot
from ogy.entries.model import ApprovalClaim, Record, Value
from ogy.entries.records import record_data
from ogy.entries.values import same_literal
from ogy.review.inspections import binding_value, fingerprint
from ogy.write.transactions import preview_batch


@pytest.mark.parametrize("pending", [False, True])
def test_proposed_three_preserves_five_and_direct_replacement_fails(pending):
    snapshot = shop()
    if pending:
        record_answer(snapshot, DECISION, "short", identity="pending", pending=True)
    snapshot = unrelated_edit_preserves_answers(snapshot)
    preview = preview_batch(snapshot, [{"address": DECISION, "patch": {"proposal": {"chose": "short"}}}])
    assert preview.snapshot is not None
    assert binding_value(preview.snapshot, "parameter/hold", ("value",)) == 5
    assert effective_answers(preview.snapshot) == effective_answers(snapshot)
    rejected(preview.snapshot, [{"address": "parameter/hold", "patch": {"value": 3}}], "R3.protected-meaning")


@pytest.mark.parametrize("field", ["answers", "claims", "receipt", "authority"])
def test_ordinary_batch_cannot_establish_assent(field):
    rejected(shop(), {"members": [], field: []}, "R1.batch-shape")


@pytest.mark.parametrize("patch", [{"answer": {"chose": "short"}}, {"answer": None}])
def test_inline_answer_writes_are_not_a_v3_operation(patch):
    rejected(shop(), [{"address": DECISION, "patch": patch}], "R1.batch-shape")


@pytest.mark.parametrize("options", [[], [{"id": "long", "sets": {"parameter/hold": {"value": 3}}}], [{"id": "renamed"}]])
def test_candidate_option_edits_do_not_replace_history(options):
    snapshot = shop()
    original = effective_answers(snapshot)
    original_fields = prescriptions(snapshot)
    result = preview_batch(snapshot, [{"address": DECISION, "patch": {"options": options}}])
    assert result.snapshot is not None, result.findings
    assert effective_answers(result.snapshot) == original
    assert prescriptions(result.snapshot) == original_fields


@pytest.mark.parametrize("patch", [{"value": None}, {"value": True}, {"value": 3}, {"unit": "hours"}])
def test_protected_fields_include_removals_and_typed_values(patch):
    rejected(shop(), [{"address": "parameter/hold", "patch": patch}], "R3.protected-meaning")


def test_removed_identity_cannot_return_and_repair_is_structural():
    snapshot = shop()
    snapshot.reserved_ids = frozenset({"Former"})
    rejected(snapshot, [{"address": "pain/former", "create": {"area": "shop"}}], "R3.protection-record")
    assert preview_batch(snapshot, [{"address": "pain/new", "create": {"area": "shop"}}]).snapshot is not None


@pytest.mark.parametrize("literal", [".nan", ".inf", "-.inf", "[.nan, .inf, -.inf, -0.0]", "0.0", "-0.0"])
def test_typed_reviewed_literals_survive_candidate_rewrites(literal):
    snapshot = shop()
    value = cast("Value", any_yaml.load_plain(literal))
    snapshot.entries["parameter/hold"].write("value", value)
    option = record_data(snapshot.entries[DECISION].options()[1])
    option["sets"] = {"parameter/hold": {"value": value, "unit": "calendar days"}}
    snapshot.entries[DECISION].write("options", [option])
    record_answer(snapshot, DECISION, "long", identity="five", synthetic=True)
    before = [item.value for item in prescriptions(snapshot)]
    snapshot = unrelated_edit_preserves_answers(snapshot)
    result = preview_batch(
        snapshot, [{"address": DECISION, "patch": {"options": [{"id": "long", "sets": {"parameter/hold": {"value": 3}}}]}}]
    )
    assert result.snapshot is not None
    assert same_literal(before, [item.value for item in prescriptions(result.snapshot)])
    rejected(snapshot, [{"address": "parameter/hold", "patch": {"value": 3}}], "R3.protected-meaning")


@pytest.mark.parametrize("depth", [1, 2, 3])
def test_hypothetical_nested_rewrites_cannot_approve_themselves(depth):
    snapshot = shop()
    snapshot.approval_claims = (ApprovalClaim("parameter/hold", (("value",),)),)
    original = deepcopy(effective_answers(snapshot))
    patch: dict[str, Value] = {"parameter/hold": {"value": 3}}
    for index in range(depth):
        patch = {DECISION: {"options": [{"id": f"nested-{index}", "sets": patch}]}}
    projected = option_snapshot(snapshot, Record({"sets": patch}))
    assert effective_answers(projected) == original
    assert any(item.value == 5 for item in prescriptions(projected))
    assert fingerprint(binding_value(projected, DECISION)) == fingerprint(binding_value(snapshot, DECISION))
