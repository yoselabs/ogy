"""Protected meaning rejects whole candidate batches (ogy-1w4a)."""

from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import pytest
from tests.v3_records import edit_options, patch_record

from ogy.v3.inspections import binding_value, fingerprint
from ogy.v3.model import ApprovalClaim, EffectiveAnswer, Record, Supersession, Value
from ogy.v3.protection import review_binding
from ogy.v3.protection_records import AnswerEvent, Authority, Grant, ProtectedBatch
from ogy.v3.records import record_data
from ogy.v3.snapshot import load
from ogy.v3.transactions import preview_batch
from ogy.v3.values import FillValue, Unresolved

DECISION = "decision/hold-policy"


def shop():
    snapshot = load(Path("tests/fixtures/v3/pet-shop"))
    snapshot.entries["parameter/hold"].write("value", 5)
    snapshot.answers = (EffectiveAnswer("five", DECISION, snapshot.entries[DECISION].options()[1]),)
    snapshot.authority = Authority(owner="actor/owner", speaker="actor/owner")
    return snapshot


def answer(snapshot, *, pending=False, by="actor/owner", delegated=""):
    option = snapshot.entries[DECISION].options()[0]
    return AnswerEvent(
        EffectiveAnswer(
            "three",
            DECISION,
            option,
            (Supersession("five", "parameter/hold", (("value",), ("unit",))),) if snapshot.answers else (),
            effective=not pending,
        ),
        by,
        delegated,
        "pending" if pending else "effective",
    )


def reviewed(snapshot, batch):
    receipt = review_binding(snapshot, batch)
    snapshot.authority = replace(snapshot.authority, receipts=(receipt,))
    return replace(batch, receipt=receipt)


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


def test_proposed_three_preserves_five_and_direct_replacement_fails():
    snapshot = shop()
    pending = preview_batch(snapshot, [{"address": DECISION, "patch": {"proposal": {"chose": "short"}}}])
    assert pending.snapshot is not None
    assert binding_value(pending.snapshot, "parameter/hold", ("value",)) == 5
    rejected(snapshot, [{"address": "parameter/hold", "patch": {"value": 3}}], "R3.protected-meaning")


def test_matching_owner_receipt_passes_and_pending_answer_preserves_policy():
    for pending in (False, True):
        snapshot = shop()
        batch = reviewed(snapshot, ProtectedBatch({"members": []}, answers=(answer(snapshot, pending=pending),)))
        result = preview_batch(snapshot, batch)
        assert result.snapshot is not None, result.findings
        assert result.can_save
        assert binding_value(result.snapshot, "parameter/hold", ("value",)) == (5 if pending else 3)


@pytest.mark.parametrize(
    "attack", ["missing", "fabricated", "meaning", "targets", "effects", "cards", "authority", "speaker", "option", "by"]
)
def test_fabricated_or_changed_display_cannot_approve(attack):
    snapshot = shop()
    batch = reviewed(snapshot, ProtectedBatch([], answers=(answer(snapshot),)))
    receipt = batch.receipt
    assert receipt is not None
    if attack == "missing":
        batch = replace(batch, receipt=None)
    elif attack == "fabricated":
        snapshot.authority = replace(snapshot.authority, receipts=())
    elif attack == "speaker":
        snapshot.authority = replace(snapshot.authority, speaker="actor/agent")
    elif attack == "by":
        forged = replace(receipt, by="actor/agent")
        snapshot.authority = replace(snapshot.authority, receipts=(forged,))
        batch = replace(batch, receipt=forged)
    elif attack == "option":
        edit_options(snapshot.entries[DECISION])[0].write("label", "Altered meaning.")
    else:
        value = () if attack in {"targets", "cards"} else "forged"
        batch = replace(batch, receipt=replace(receipt, **{attack: value}))
    rejected(snapshot, batch, "R3.assent")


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


@pytest.mark.parametrize("value", [Unresolved.UNKNOWN, FillValue("days"), {"nested": [Unresolved.UNKNOWN]}])
def test_unresolved_selected_effect_never_activates(value):
    snapshot = shop()
    patch_record(edit_options(snapshot.entries[DECISION])[0]).child("parameter/hold").write("value", value)
    batch = reviewed(snapshot, ProtectedBatch([], answers=(answer(snapshot),)))
    rejected(snapshot, batch, "R3.unresolved-activation")


def test_pending_condition_cannot_claim_effective_and_replay_cannot_rewrite_history():
    snapshot = shop()
    event = replace(answer(snapshot), condition="pending")
    rejected(snapshot, reviewed(snapshot, ProtectedBatch([], answers=(event,))), "R3.unresolved-activation")
    old = replace(answer(snapshot), answer=replace(answer(snapshot).answer, id="five"))
    rejected(snapshot, reviewed(snapshot, ProtectedBatch([], answers=(old,))), "R3.protected-history")


@pytest.mark.parametrize("attack", ["valid", "missing", "self", "subdelegate", "future", "condition", "owner-replacement"])
def test_delegation_uses_only_bounded_snapshot_grants(attack):
    snapshot = shop()
    snapshot.answers = () if attack != "owner-replacement" else snapshot.answers
    snapshot.authority = Authority(
        owner="actor/owner", speaker="actor/agent", grants=(Grant("grant", "actor/owner", "actor/agent", (DECISION,)),)
    )
    grant = snapshot.authority.grants[0]
    if attack == "missing":
        snapshot.authority = replace(snapshot.authority, grants=())
    elif attack in {"self", "subdelegate"}:
        snapshot.authority = replace(snapshot.authority, grants=(replace(grant, by="actor/agent" if attack == "self" else "actor/other"),))
    elif attack == "future":
        snapshot.authority = replace(snapshot.authority, grants=(replace(grant, decisions=("area/shop",)),))
    elif attack == "condition":
        snapshot.authority = replace(snapshot.authority, grants=(replace(grant, effective=False),))
    batch = reviewed(snapshot, ProtectedBatch([], answers=(answer(snapshot, by="actor/agent", delegated="grant"),)))
    if attack == "valid":
        assert preview_batch(snapshot, batch).snapshot is not None
    else:
        rejected(snapshot, batch, "R3.authority")


def test_approval_claim_also_requires_owner_receipt():
    snapshot = shop()
    batch = ProtectedBatch([], claims=(ApprovalClaim("parameter/hold", (("value",),)),))
    rejected(snapshot, batch, "R3.assent")
    assert preview_batch(snapshot, reviewed(snapshot, batch)).snapshot is not None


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


def test_unknown_pending_effect_can_be_recorded_without_activation():
    snapshot = shop()
    patch_record(edit_options(snapshot.entries[DECISION])[0]).child("parameter/hold").write("value", FillValue("duration"))
    batch = reviewed(snapshot, ProtectedBatch([], answers=(answer(snapshot, pending=True),)))
    result = preview_batch(snapshot, batch)
    assert result.snapshot is not None
    assert binding_value(result.snapshot, "parameter/hold", ("value",)) == 5


def test_mixed_valid_and_invalid_answers_reject_atomically():
    snapshot = shop()
    event = answer(snapshot)
    invalid = replace(event, answer=replace(event.answer, id="other"), by="actor/imposter")
    batch = reviewed(snapshot, ProtectedBatch([], answers=(event, invalid)))
    rejected(snapshot, batch, "R3.authority")


def test_agent_cannot_replace_owner_through_a_different_decision():
    snapshot = shop()
    other = "decision/other"
    option = snapshot.entries[DECISION].options()[0]
    snapshot.add(Record({"kind": "decision", "id": "other", "area": "shop", "options": [record_data(option)]}))
    snapshot.authority = Authority(owner="actor/owner", speaker="actor/agent", grants=(Grant("g", "actor/owner", "actor/agent", (other,)),))
    event = AnswerEvent(EffectiveAnswer("other", other, option), "actor/agent", "g")
    batch = reviewed(snapshot, ProtectedBatch([], answers=(event,)))
    rejected(snapshot, batch, "R3.protected-meaning")


def test_delegated_answer_cannot_subdelegate_in_its_selected_option():
    snapshot = shop()
    snapshot.answers = ()
    edit_options(snapshot.entries[DECISION])[0].write("delegates", {"targets": [DECISION]})
    snapshot.authority = Authority(
        owner="actor/owner", speaker="actor/agent", grants=(Grant("g", "actor/owner", "actor/agent", (DECISION,)),)
    )
    batch = reviewed(snapshot, ProtectedBatch([], answers=(answer(snapshot, by="actor/agent", delegated="g"),)))
    rejected(snapshot, batch, "R3.authority")


def test_agent_authored_owner_record_supplies_no_identity():
    snapshot = shop()
    snapshot.authority = replace(snapshot.authority, speaker="actor/agent")
    batch = ProtectedBatch([{"address": "actor/owner", "create": {"area": "shop", "nature": "human"}}], answers=(answer(snapshot),))
    rejected(snapshot, reviewed(snapshot, batch), "R3.authority")


def test_selected_effect_cannot_hide_approval_or_history_edits():
    snapshot = shop()
    patch_record(edit_options(snapshot.entries[DECISION])[0]).write(
        "decision/other", {"area": "shop", "options": [{"id": "yes"}], "answer": {"chose": "yes"}}
    )
    batch = reviewed(snapshot, ProtectedBatch([], answers=(answer(snapshot),)))
    rejected(snapshot, batch, "R3.assent")


def test_approval_receipt_cannot_certify_mismatching_meaning():
    snapshot = shop()
    snapshot.entries["parameter/hold"].write("value", 3)
    batch = reviewed(snapshot, ProtectedBatch([], claims=(ApprovalClaim("parameter/hold", (("value",),)),)))
    rejected(snapshot, batch, "R3.assent")


def test_same_batch_cannot_rewrite_the_selected_display():
    snapshot = shop()
    options = deepcopy(record_data(snapshot.entries[DECISION])["options"])
    assert isinstance(options, list) and isinstance(options[0], dict)
    options[0]["label"] = "A different displayed choice."
    batch = ProtectedBatch([{"address": DECISION, "patch": {"options": options}}], answers=(answer(snapshot),))
    rejected(snapshot, reviewed(snapshot, batch), "R3.assent")


def test_delegate_cannot_displace_owner_prescriptions_without_writing_a_target():
    snapshot = shop()
    snapshot.add(Record({"kind": "decision", "id": "other", "area": "shop", "options": [{"id": "erase"}]}))
    snapshot.authority = Authority(
        owner="actor/owner", speaker="actor/agent", grants=(Grant("g", "actor/owner", "actor/agent", ("decision/other",)),)
    )
    event = AnswerEvent(
        EffectiveAnswer("erased", "decision/other", Record({"id": "erase"}), (Supersession("five", "parameter/hold", (("value",),)),)),
        "actor/agent",
        "g",
    )
    rejected(snapshot, reviewed(snapshot, ProtectedBatch([], answers=(event,))), "R3.authority")


def test_selected_effect_cannot_reuse_removed_identity():
    snapshot = shop()
    snapshot.reserved_ids = frozenset({"former"})
    patch_record(edit_options(snapshot.entries[DECISION])[0]).write("pain/former", {"area": "shop"})
    result = preview_batch(snapshot, reviewed(snapshot, ProtectedBatch([], answers=(answer(snapshot),))))
    assert result.snapshot is None
    assert any(f.check == "R3" and f.responsible_party == "agent" for f in result.findings)


@pytest.mark.parametrize("change", ["target", "constitution", "grant"])
def test_changed_snapshot_invalidates_retained_receipt(change):
    snapshot = shop()
    snapshot.add(Record({"kind": "area", "id": "constitution", "area": "constitution", "says": "Owner decides."}))
    batch = reviewed(snapshot, ProtectedBatch([], answers=(answer(snapshot),)))
    if change == "target":
        snapshot.entries["parameter/hold"].write("value", 7)
    elif change == "constitution":
        snapshot.entries["area/constitution"].write("says", "Changed constitution.")
    else:
        snapshot.authority = replace(snapshot.authority, grants=(Grant("new", "actor/owner", "actor/agent", (DECISION,)),))
    rejected(snapshot, batch, "R3.assent")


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


def test_delegated_effect_cannot_rewrite_its_selected_option():
    snapshot = shop()
    snapshot.answers = ()
    option = edit_options(snapshot.entries[DECISION])[0]
    patch_record(option).write(DECISION, {"options": [{"id": "short", "sets": {"parameter/hold": {"value": 1}}}]})
    snapshot.authority = Authority(
        owner="actor/owner", speaker="actor/agent", grants=(Grant("g", "actor/owner", "actor/agent", (DECISION,)),)
    )
    batch = reviewed(snapshot, ProtectedBatch([], answers=(answer(snapshot, by="actor/agent", delegated="g"),)))
    rejected(snapshot, batch, "R3.assent")


@pytest.mark.parametrize("value", [FillValue("duration"), Unresolved.UNKNOWN])
def test_unresolved_whole_sets_cannot_activate_or_supersede(value):
    snapshot = shop()
    edit_options(snapshot.entries[DECISION])[0].write("sets", value)
    batch = reviewed(snapshot, ProtectedBatch([], answers=(answer(snapshot),)))
    rejected(snapshot, batch, "R3.unresolved-activation")


def test_answer_removal_reserves_normalised_bare_identity_across_kinds():
    snapshot = shop()
    snapshot.add(Record({"kind": "pain", "id": "Former", "area": "shop"}))
    patch_record(edit_options(snapshot.entries[DECISION])[0]).write("pain/Former", None)
    result = preview_batch(snapshot, reviewed(snapshot, ProtectedBatch([], answers=(answer(snapshot),))))
    assert result.snapshot is not None, result.findings
    assert "pain/Former" not in result.snapshot.entries
    assert "former" in result.snapshot.reserved_ids
    rejected(result.snapshot, [{"address": "term/former", "create": {"area": "shop", "says": "Former."}}], "R3.protection-record")


def test_in_scope_delegated_answer_needs_no_owner_receipt():
    snapshot = shop()
    snapshot.answers = ()
    snapshot.authority = Authority(
        owner="actor/owner", speaker="actor/agent", grants=(Grant("g", "actor/owner", "actor/agent", (DECISION,)),)
    )
    batch = ProtectedBatch({"members": []}, answers=(answer(snapshot, by="actor/agent", delegated="g"),))
    result = preview_batch(snapshot, batch)
    assert result.snapshot is not None, result.findings
    assert result.can_save
    assert binding_value(result.snapshot, "parameter/hold", ("value",)) == 3


def test_projected_effect_cannot_activate_another_dangling_answer():
    snapshot = shop()
    snapshot.add(Record({"kind": "decision", "id": "other", "area": "shop", "answer": {"chose": "later"}}))
    patch_record(edit_options(snapshot.entries[DECISION])[0]).write(
        "decision/other", {"options": [{"id": "later", "sets": {"parameter/hold": {"value": 1}}}]}
    )
    rejected(snapshot, reviewed(snapshot, ProtectedBatch([], answers=(answer(snapshot),))), "R3.assent")


def test_same_projection_cannot_remove_and_reuse_an_identity():
    snapshot = shop()
    snapshot.add(Record({"kind": "pain", "id": "Former", "area": "shop"}))
    patches = patch_record(edit_options(snapshot.entries[DECISION])[0])
    patches.write("pain/Former", None)
    patches.write("term/former", {"area": "shop", "says": "Former."})
    rejected(snapshot, reviewed(snapshot, ProtectedBatch([], answers=(answer(snapshot),))), "R3.protection-record")


def test_combined_answers_must_match_the_final_projected_effects():
    snapshot = shop()
    snapshot.add(
        Record({"kind": "decision", "id": "other", "area": "shop", "options": [{"id": "one", "sets": {"parameter/hold": {"value": 1}}}]})
    )
    option = snapshot.entries["decision/other"].options()[0]
    other = AnswerEvent(EffectiveAnswer("one", "decision/other", option), "actor/owner")
    rejected(snapshot, reviewed(snapshot, ProtectedBatch([], answers=(answer(snapshot), other))), "R3.assent")
