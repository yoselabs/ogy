"""Protected meaning rejects whole candidate batches (ogy-1w4a, ogy-dqfo)."""

from copy import deepcopy
from pathlib import Path
from typing import cast

import pytest
from any_yaml import load_plain
from tests.v3_protection import (
    DECISION,
    candidate_findings,
    claim_findings,
    encoded_policy,
    independent_answers,
    pending_selection_has_no_missing_option_obligation,
    rejected,
    shop,
    unrelated_edit_preserves_answers,
)
from tests.v3_records import load_fixture

from ogy.v3.assignments import effective_answers, prescriptions
from ogy.v3.candidates import option_snapshot
from ogy.v3.checks import check
from ogy.v3.inspections import binding_value, fingerprint
from ogy.v3.model import ApprovalClaim, EffectiveAnswer, Record, Supersession, Value, same_literal
from ogy.v3.readiness import Readiness
from ogy.v3.records import record_data
from ogy.v3.transactions import preview_batch


@pytest.mark.parametrize("encoding", ["inline", "explicit", "mirrored"])
@pytest.mark.parametrize("path", ["direct", "preview"])
@pytest.mark.parametrize("clear_answer", [False, True])
def test_projected_removal_of_reviewed_option_blocks_readiness(encoding, path, clear_answer):
    """ogy-cei8: Every answer encoding reports C1 when a projection removes its reviewed option."""
    snapshot = load_fixture(Path("tests/fixtures/v3/pet-shop"))
    snapshot.entries["parameter/hold"].write("value", 5)
    decision = snapshot.entries[DECISION]
    decision.write("answer", {"chose": "long"})
    if encoding != "inline":
        snapshot.answers = effective_answers(snapshot)
    if encoding == "explicit":
        decision.drop("answer")
    long = record_data(decision.options()[1])
    decision.write("proposal", {"chose": "short"})
    patch: Value = {"options": [{"id": "other"}], "proposal": {"chose": "other"}, **({"answer": None} if clear_answer else {})}
    decision.write("options", [{"id": "short", "sets": {DECISION: patch}}, long])
    if path == "direct":
        findings = tuple(check(snapshot))
    else:
        result = preview_batch(snapshot, [{"address": "parameter/hold", "patch": {"says": "Shop hold duration."}}])
        assert result.snapshot is not None, result.findings
        snapshot, findings = result.snapshot, result.findings
    readiness = Readiness(snapshot, "flow/launch", findings)
    assert readiness.exit_code == 1, readiness.render()
    assert [(f.variant.value, f.subject, f.field_path) for f in findings if f.variant.value == "C1.answer-option"] == [
        ("C1.answer-option", f"{DECISION}#options/short/{DECISION}", "answer.chose")
    ]


@pytest.mark.parametrize("encoding", ["explicit", "mirrored"])
@pytest.mark.parametrize("path", ["direct", "preview"])
@pytest.mark.parametrize("source", ["answers", "reviewed_answers"])
@pytest.mark.parametrize("effective", [False, True])
@pytest.mark.parametrize("clear_answer", [False, True])
def test_pending_selection_has_no_missing_option_obligation(encoding, path, source, effective, clear_answer):
    """ogy-gl5x: Pending mirrors create no C1 obligation; effective selections still do."""
    pending_selection_has_no_missing_option_obligation(encoding, path, source, effective, clear_answer)


@pytest.mark.parametrize("encoding", ["inline", "explicit", "mirrored"])
@pytest.mark.parametrize("path", ["direct", "preview"])
def test_coordinated_projected_option_rename_keeps_readiness(encoding, path):
    """ogy-cei8 C2: A consistent projected selection rename is not a missing option."""
    snapshot = load_fixture(Path("tests/fixtures/v3/pet-shop"))
    snapshot.entries["parameter/hold"].write("value", 5)
    decision = snapshot.entries[DECISION]
    decision.write("answer", {"chose": "long"})
    if encoding != "inline":
        snapshot.answers = effective_answers(snapshot)
    if encoding == "explicit":
        decision.drop("answer")
    long = record_data(decision.options()[1])
    renamed: Value = {**long, "id": "renamed"}
    decision.write(
        "options",
        [
            {"id": "short", "sets": {DECISION: {"options": [renamed], "answer": {"chose": "renamed"}, "proposal": {"chose": "renamed"}}}},
            long,
        ],
    )
    if path == "direct":
        findings = tuple(check(snapshot))
    else:
        result = preview_batch(snapshot, [{"address": "parameter/hold", "patch": {"says": "Shop hold duration."}}])
        assert result.snapshot is not None, result.findings
        snapshot, findings = result.snapshot, result.findings
    assert not [f for f in findings if f.variant.value == "C1.answer-option"]
    readiness = Readiness(snapshot, "flow/launch", findings)
    assert readiness.exit_code == 0, readiness.render()


@pytest.mark.parametrize("path", ["direct", "preview"])
@pytest.mark.parametrize("displaced", [False, True])
@pytest.mark.parametrize("mirror", [None, "long", "new"])
def test_only_surviving_reviewed_options_must_remain(path, displaced, mirror):
    """ogy-cei8 C1: Full supersession releases an old option; partial supersession keeps it required."""
    snapshot = shop()
    assert snapshot.answers is not None
    old = snapshot.answers[0]
    replacement = Record({"id": "new", "sets": {"parameter/hold": {"value": 5, "unit": "calendar days"}}})
    snapshot.answers += (
        EffectiveAnswer("new", DECISION, replacement, (Supersession(old.id, "parameter/hold", ((),) if displaced else (("value",),)),)),
    )
    decision = snapshot.entries[DECISION]
    if mirror is not None:
        decision.write("answer", {"chose": mirror})
    decision.write(
        "options",
        [
            {"id": "short", "sets": {DECISION: {"options": [record_data(replacement)], "proposal": {"chose": "new"}}}},
            record_data(old.option),
            record_data(replacement),
        ],
    )
    if path == "direct":
        findings = tuple(check(snapshot))
    else:
        result = preview_batch(snapshot, [{"address": "parameter/hold", "patch": {"says": "Shop hold duration."}}])
        assert result.snapshot is not None, result.findings
        snapshot, findings = result.snapshot, result.findings
    missing = [f for f in findings if f.variant.value == "C1.answer-option"]
    assert bool(missing) == (not displaced), missing
    readiness = Readiness(snapshot, "flow/launch", findings)
    assert readiness.exit_code == int(not displaced), readiness.render()


@pytest.mark.parametrize("path", ["direct", "preview"])
@pytest.mark.parametrize("removed", ["long", "units", None])
def test_mirrored_selection_keeps_independent_reviewed_options_required(path, removed):
    """ogy-cei8 A3: Mirroring a reviewed value cannot hide a separately reviewed unit's removed option."""
    snapshot = shop()
    long: dict[str, Value] = {"id": "long", "sets": {"parameter/hold": {"value": 5}}}
    units: dict[str, Value] = {"id": "units", "sets": {"parameter/hold": {"unit": "calendar days"}}}
    snapshot.answers = (
        EffectiveAnswer("five", DECISION, Record(long)),
        EffectiveAnswer("days", DECISION, Record(units)),
    )
    if removed is None:
        patch: dict[str, Value] = {
            "options": [{**long, "id": "renamed"}, units],
            "answer": {"chose": "renamed"},
            "proposal": {"chose": "renamed"},
        }
    else:
        patch = {"options": [units if removed == "long" else long], "proposal": {"chose": "units" if removed == "long" else "long"}}
    snapshot.entries[DECISION].write("answer", {"chose": "long"})
    snapshot.entries[DECISION].write(
        "options",
        [
            {"id": "short", "sets": {DECISION: patch}},
            long,
            units,
        ],
    )
    if path == "direct":
        findings = tuple(check(snapshot))
    else:
        result = preview_batch(snapshot, [{"address": "parameter/hold", "patch": {"says": "Shop hold duration."}}])
        assert result.snapshot is not None, result.findings
        snapshot, findings = result.snapshot, result.findings
    missing = [f for f in findings if f.variant.value == "C1.answer-option"]
    assert [(f.subject, f.occurrence) for f in missing] == (
        [(f"{DECISION}#options/short/{DECISION}", ("answer", "chose", removed))] if removed is not None else []
    )
    readiness = Readiness(snapshot, "flow/launch", findings)
    assert readiness.exit_code == int(removed is not None), readiness.render()


@pytest.mark.parametrize("path", ["direct", "preview"])
def test_nested_missing_selection_remains_visible_after_another_is_missing(path):
    """ogy-cei8 A1: An outer out-of-scope alpha hole cannot mask an inner in-scope beta hole."""
    snapshot = load_fixture(Path("tests/fixtures/v3/pet-shop"))
    remote = "decision/remote"
    alpha: Value = {"id": "alpha"}
    beta: Value = {"id": "beta"}
    other: Value = {"id": "other"}
    inner: Value = {"id": "inner", "sets": {remote: {"options": [other], "proposal": {"chose": "other"}}}}
    outer: Value = {
        "id": "outer",
        "sets": {
            remote: {"options": [beta], "proposal": {"chose": "beta"}},
            DECISION: {"options": [inner], "proposal": {"chose": "inner"}},
        },
    }
    snapshot.add(Record({"kind": "decision", "id": "remote", "area": "shop", "options": [alpha, beta, outer]}))
    snapshot.answers = (
        EffectiveAnswer("alpha", remote, Record({"id": "alpha"})),
        EffectiveAnswer("beta", remote, Record({"id": "beta"})),
    )
    if path == "direct":
        findings = tuple(check(snapshot))
    else:
        result = preview_batch(snapshot, [{"address": "parameter/hold", "patch": {"says": "Shop hold duration."}}])
        assert result.snapshot is not None, result.findings
        snapshot, findings = result.snapshot, result.findings
    missing = [f for f in findings if f.variant.value == "C1.answer-option"]
    readiness = Readiness(snapshot, "flow/launch", findings)
    assert readiness.exit_code == 1, readiness.render()
    assert any("beta" in f.text for f in readiness.scoped)
    assert {f.occurrence for f in missing} == {("answer", "chose", "alpha"), ("answer", "chose", "beta")}


@pytest.mark.parametrize("pending_answer", [False, True])
def test_proposed_three_preserves_five_and_direct_replacement_fails(pending_answer):
    snapshot = shop()
    if pending_answer:
        assert snapshot.answers is not None
        snapshot.answers += (EffectiveAnswer("three", DECISION, snapshot.entries[DECISION].options()[0], effective=False),)
    snapshot = unrelated_edit_preserves_answers(snapshot)
    pending = preview_batch(snapshot, [{"address": DECISION, "patch": {"proposal": {"chose": "short"}}}])
    assert pending.snapshot is not None
    assert binding_value(pending.snapshot, "parameter/hold", ("value",)) == 5
    assert pending.snapshot.answers == snapshot.answers
    rejected(pending.snapshot, [{"address": "parameter/hold", "patch": {"value": 3}}], "R3.protected-meaning")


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
@pytest.mark.parametrize("encoding", ["inline", "explicit"])
def test_fingerprint_changing_chosen_option_is_refused(value, replacement, encoding):
    """ogy-dqfo S: An inspected signed-zero rewrite cannot change approved meaning."""
    snapshot = shop()
    snapshot.answers = None
    decision = snapshot.entries[DECISION]
    option = record_data(decision.options()[1])
    option["sets"] = {"parameter/hold": {"value": value, "unit": "calendar days"}}
    decision.write("options", [option])
    decision.write("answer", {"chose": "long"})
    snapshot.entries["parameter/hold"].write("value", value)
    if encoding == "explicit":
        snapshot.answers = effective_answers(snapshot)
        decision.drop("answer")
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


@pytest.mark.parametrize("literal", [".nan", ".inf", "-.inf", "[.nan, .inf, -.inf, -0.0]"])
@pytest.mark.parametrize("encoding", ["inline", "explicit"])
def test_nonfinite_approval_allows_unrelated_edit_and_refuses_replacement(literal, encoding):
    """ogy-uy2y/ogy-9c1q: Inspected edits preserve frozen prescriptions in either encoding."""
    snapshot = shop()
    snapshot.answers = None
    decision = snapshot.entries[DECISION]
    option = record_data(decision.options()[1])
    option["sets"] = {"parameter/hold": {"value": cast("Value", load_plain(literal)), "unit": "calendar days"}}
    decision.write("options", [option])
    decision.write("answer", {"chose": "long"})
    snapshot.entries["parameter/hold"].write("value", cast("Value", load_plain(literal)))
    if encoding == "explicit":
        snapshot.answers = effective_answers(snapshot)
        decision.drop("answer")
    pain = "pain/abandoned-reservations"
    batch: Value = {
        "members": [{"address": pain, "patch": {"says": "Shoppers abandon reservations."}}],
        "inspection": {"targets": [{"address": pain, "seen": fingerprint(record_data(snapshot.entries[pain]))}]},
    }
    result = preview_batch(snapshot, batch)
    assert result.can_save, result.findings
    assert result.snapshot is not None
    assert result.snapshot.entries[pain].text("says") == "Shoppers abandon reservations."
    before, after = prescriptions(snapshot), prescriptions(result.snapshot)
    assert [(p.answer, p.target, p.path) for p in before] == [(p.answer, p.target, p.path) for p in after]
    assert same_literal([p.value for p in before], [p.value for p in after])
    replacements: tuple[tuple[str, dict[str, Value]], ...] = (
        ("parameter/hold", {"value": 3}),
        (DECISION, {"options": [{**option, "sets": {"parameter/hold": {"value": 3, "unit": "calendar days"}}}]}),
    )
    for target, patch in replacements:
        replacement: Value = {
            "members": [{"address": target, "patch": patch}],
            "inspection": {"targets": [{"address": target, "seen": fingerprint(record_data(snapshot.entries[target]))}]},
        }
        rejected(snapshot, replacement, "R3.protected-meaning" if target == "parameter/hold" else "R3.protected-history")


@pytest.mark.parametrize(
    "field,literal",
    [("says", '"\\uD800"'), ("value", "0x1" + "0" * 3572)],
    ids=["lone-surrogate", "oversized-integer"],
)
@pytest.mark.parametrize("encoding", ["inline", "explicit"])
def test_unfingerprintable_prescription_refuses_unrelated_edit(field, literal, encoding):
    """ogy-uy2y round 2: Every surviving prescription must admit a fingerprint before saving."""
    snapshot = shop()
    snapshot.answers = None
    decision = snapshot.entries[DECISION]
    patch = cast("dict[str, Value]", load_plain(f"{field}: {literal}"))
    option = record_data(decision.options()[1])
    option["sets"] = {"parameter/hold": patch}
    decision.write("options", [option])
    decision.write("answer", {"chose": "long"})
    snapshot.entries["parameter/hold"].write(field, patch[field])
    if encoding == "explicit":
        snapshot.answers = effective_answers(snapshot)
        decision.drop("answer")
    pain = "pain/abandoned-reservations"
    batch: Value = {
        "members": [{"address": pain, "patch": {"says": "Shoppers abandon reservations."}}],
        "inspection": {"targets": [{"address": pain, "seen": fingerprint(record_data(snapshot.entries[pain]))}]},
    }
    rejected(snapshot, batch, "R1.batch-shape")


@pytest.mark.parametrize("encoding", ["inline", "explicit", "mirrored"])
@pytest.mark.parametrize("path", ["direct", "preview"])
def test_switching_reviewed_choice_traverses_reserved_identity(encoding, path, self_approving_candidate):
    """ogy-cky1 review A1: A changed selection on an answered decision still checks structural effects."""
    snapshot, _, _ = self_approving_candidate
    snapshot.approval_claims = ()
    snapshot.add(Record({"kind": "term", "id": "extra", "area": "shop", "says": "Extra."}))
    snapshot.add(
        Record(
            {
                "kind": "decision",
                "id": "other",
                "area": "shop",
                "because": ["pain/abandoned-reservations"],
                "options": [{"id": "keep"}, {"id": "edit", "sets": {"term/extra": {"says": "Edited."}}}],
                "answer": {"chose": "keep"},
            }
        )
    )
    encoded_policy(snapshot, encoding)
    option: dict[str, Value] = {"id": "candidate", "sets": {"term/extra": None, "decision/other": {"answer": {"chose": "edit"}}}}
    if path == "direct":
        current, findings = candidate_findings(snapshot, option, path)
    else:
        entry = snapshot.entries[DECISION]
        result = preview_batch(
            snapshot, [{"address": DECISION, "patch": {"options": [*[record_data(o) for o in entry.options()], option]}}]
        )
        assert result.snapshot is None, result.findings
        current, findings = snapshot, result.findings
    subject = f"{DECISION}#options/candidate/decision/other#options/edit/term/extra"
    assert claim_findings(findings) == {("R1.entry-id", subject, "id"), ("R1.entry-shape", subject, "area")}
    assert Readiness(current, "flow/launch", tuple(findings)).exit_code == 3


@pytest.mark.parametrize("encoding", ["explicit", "mirrored"])
@pytest.mark.parametrize("path", ["direct", "preview"])
def test_fresh_choice_compares_all_active_reviewed_answers(encoding, path, self_approving_candidate):
    """ogy-1vrk review A2: A fresh selection cannot disappear behind several active answers."""
    snapshot, _, _ = self_approving_candidate
    long, _ = independent_answers(snapshot, encoding)
    snapshot.add(snapshot.entries[DECISION].patched(Record({"id": "other", "options": [long], "answer": None})))
    assert snapshot.answers is not None
    snapshot.answers += (EffectiveAnswer("other", "decision/other", Record(long)),)
    current, findings = candidate_findings(snapshot, {"id": "candidate", "sets": {DECISION: {"answer": {"chose": "three"}}}}, path)
    assert claim_findings(findings) == {("C9d.assignment-conflict", f"{DECISION}#options/candidate/parameter/hold", "value")}
    assert Readiness(current, "flow/launch", tuple(findings)).exit_code == 1


@pytest.mark.parametrize("encoding", ["explicit", "mirrored"])
@pytest.mark.parametrize("path", ["direct", "preview"])
@pytest.mark.parametrize("rewrite", [False, True])
def test_clearing_one_mirror_preserves_independent_answer(encoding, path, rewrite, self_approving_candidate):
    """ogy-1vrk review A3/C2: Clearing a unit mirror neither erases a value rewrite nor withdraws its independent approval."""
    snapshot, _, _ = self_approving_candidate
    long, units = independent_answers(snapshot, encoding, mirror="units")
    patch: dict[str, Value] = {"answer": None}
    expected = set()
    if rewrite:
        snapshot.add(
            Record(
                {
                    "kind": "decision",
                    "id": "other",
                    "area": "shop",
                    "because": ["pain/abandoned-reservations"],
                    "options": [long],
                    "answer": {"chose": "long"},
                }
            )
        )
        assert snapshot.answers is not None
        snapshot.answers += (EffectiveAnswer("other", "decision/other", Record(long)),)
        patch["options"] = [
            {"id": "long", "sets": {"parameter/hold": {"value": 3}}},
            units,
            record_data(snapshot.entries[DECISION].options()[2]),
        ]
        expected = {("C9d.assignment-conflict", f"{DECISION}#options/candidate/parameter/hold", "value")}
    else:
        snapshot.entries[DECISION].write("options", [long, units])
        snapshot.approval_claims = (ApprovalClaim("parameter/hold", (("value",),)),)
    current, findings = candidate_findings(snapshot, {"id": "candidate", "sets": {DECISION: patch}}, path)
    assert claim_findings(findings) == expected
    assert Readiness(current, "flow/launch", tuple(findings)).exit_code == int(rewrite)


@pytest.mark.parametrize("encoding", ["inline", "explicit", "mirrored"])
@pytest.mark.parametrize("path", ["direct", "preview"])
def test_deselected_rewrite_remains_an_assignment_comparison(encoding, path, self_approving_candidate):
    """ogy-1vrk review A3: Rewriting a mirrored option and clearing that mirror still compares the changed effect."""
    snapshot, _, _ = self_approving_candidate
    snapshot.approval_claims = ()
    snapshot.add(snapshot.entries[DECISION].patched(Record({"id": "other"})))
    encoded_policy(snapshot, encoding)
    patch = {"answer": None, "options": [{"id": "long", "sets": {"parameter/hold": {"value": 3}}}]}
    current, findings = candidate_findings(snapshot, {"id": "candidate", "sets": {DECISION: patch}}, path)
    assert claim_findings(findings) == {("C9d.assignment-conflict", f"{DECISION}#options/candidate/parameter/hold", "value")}
    assert Readiness(current, "flow/launch", tuple(findings)).exit_code == 1


@pytest.mark.parametrize("encoding", ["explicit", "mirrored"])
@pytest.mark.parametrize("path", ["direct", "preview"])
@pytest.mark.parametrize("reviewed_id", ["decision/other", "three"])
def test_hypothetical_origin_cannot_equal_reviewed_answer_identity(encoding, path, reviewed_id, self_approving_candidate):
    """ogy-cky1 review A4: A decision address used as a reviewed id cannot hide another decision's hypothetical assignment."""
    snapshot, long, _ = self_approving_candidate
    snapshot.approval_claims = ()
    snapshot.answers = (
        EffectiveAnswer(reviewed_id, DECISION, Record(long), (Supersession("candidate:decision/other", "parameter/hold", (("value",),)),)),
    )
    if encoding == "explicit":
        snapshot.entries[DECISION].drop("answer")
    snapshot.add(
        Record(
            {
                "kind": "decision",
                "id": "other",
                "area": "shop",
                "because": ["pain/abandoned-reservations"],
                "options": [{"id": "three", "sets": {"parameter/hold": {"value": 3}}}],
            }
        )
    )
    current, findings = candidate_findings(snapshot, {"id": "candidate", "sets": {"decision/other": {"answer": {"chose": "three"}}}}, path)
    assert claim_findings(findings) == {("C9d.assignment-conflict", f"{DECISION}#options/candidate/parameter/hold", "value")}
    assert Readiness(current, "flow/launch", tuple(findings)).exit_code == 1


@pytest.mark.parametrize("encoding", ["explicit", "mirrored"])
@pytest.mark.parametrize("path", ["direct", "preview"])
@pytest.mark.parametrize("difference", ["value", "unit"])
def test_unrelated_projection_preserves_existing_candidate_difference(encoding, path, difference, self_approving_candidate):
    """ogy-vm8j review C1: A pre-existing candidate/evidence mismatch cannot become a hypothetical rewrite after a description edit."""
    snapshot, long, _ = self_approving_candidate
    snapshot.answers = (EffectiveAnswer("five", DECISION, Record(long)),)
    if difference == "value":
        snapshot.approval_claims = ()
        snapshot.add(snapshot.entries[DECISION].patched(Record({"id": "other", "options": [long], "answer": None})))
        snapshot.answers += (
            EffectiveAnswer("other", "decision/other", Record(long)),
            EffectiveAnswer("pending", DECISION, Record({"id": "long", "sets": {"parameter/hold": {"value": 3}}}), effective=False),
        )
    snapshot.entries[DECISION].write(
        "options", [{"id": "long", "sets": {"parameter/hold": {difference: 3 if difference == "value" else "calendar days"}}}]
    )
    if encoding == "explicit":
        snapshot.entries[DECISION].drop("answer")
    history = deepcopy(snapshot.answers)
    current, findings = candidate_findings(snapshot, {"id": "candidate", "sets": {DECISION: {"says": "Hold duration policy."}}}, path)
    assert claim_findings(findings) == set()
    assert Readiness(current, "flow/launch", tuple(findings)).exit_code == 0
    assert current.answers == history


@pytest.mark.parametrize("encoding", ["inline", "explicit", "mirrored"])
@pytest.mark.parametrize("path", ["direct", "preview"])
@pytest.mark.parametrize("change", ["rewrite", "remove"])
def test_reviewed_prescriptions_survive_hypothetical_rewrite_and_removal(encoding, path, change, self_approving_candidate):
    """ogy-vm8j: Rewriting agreeing choices conflicts; removing the only approval cannot preserve its claim."""
    snapshot, _, _ = self_approving_candidate
    snapshot.entries["parameter/hold"].write("because", ["pain/abandoned-reservations"])
    if change == "rewrite":
        other = snapshot.entries[DECISION].patched(Record({"id": "other"}))
        snapshot.add(other)
    encoded_policy(snapshot, encoding)
    patch = None if change == "remove" else {"options": [{"id": "long", "sets": {"parameter/hold": {"value": 3}}}]}
    option = {"id": "candidate", "sets": {DECISION: patch}}
    _, findings = candidate_findings(snapshot, option, path)
    rule = "C9d" if change == "rewrite" else "C10a"
    assert any(f.check == rule and "#options/candidate/" in f.subject for f in findings), findings


@pytest.mark.parametrize("reference", ["candidate:decision/other", "unrelated-absent"])
@pytest.mark.parametrize("path", ["direct", "preview"])
def test_absent_supersession_cannot_hide_projected_conflict(reference, path, self_approving_candidate):
    """ogy-cky1: An absent supersession never displaces a hypothetical conflicting selection."""
    snapshot, long, _ = self_approving_candidate
    snapshot.add(
        snapshot.entries[DECISION].patched(
            Record({"id": "other", "answer": None, "options": [{"id": "three", "sets": {"parameter/hold": {"value": 3}}}]})
        )
    )
    snapshot.answers = (EffectiveAnswer("five", DECISION, Record(long), (Supersession(reference, "parameter/hold", (("value",),)),)),)
    option = {"id": "candidate", "sets": {"decision/other": {"answer": {"chose": "three"}}}}
    _, findings = candidate_findings(snapshot, option, path)
    assert any(f.check == "C9d" and "#options/candidate/" in f.subject for f in findings), findings


@pytest.mark.parametrize("echo", [False, True])
@pytest.mark.parametrize("encoding", ["explicit", "mirrored"])
@pytest.mark.parametrize("path", ["direct", "preview"])
def test_echo_does_not_hide_another_active_answer_rewrite(echo, encoding, path, self_approving_candidate):
    """ogy-1vrk: Every active reviewed option is compared, even when another choice is echoed."""
    snapshot, long, _ = self_approving_candidate
    units: dict[str, Value] = {"id": "units", "sets": {"parameter/hold": {"unit": "calendar days"}}}
    snapshot.entries[DECISION].write("options", [long, units])
    snapshot.add(snapshot.entries[DECISION].patched(Record({"id": "other", "options": [long]})))
    encoded_policy(snapshot, encoding)
    assert snapshot.answers is not None
    snapshot.answers += (EffectiveAnswer("units", DECISION, Record(units)),)
    patch: dict[str, Value] = {"options": [{"id": "long", "sets": {"parameter/hold": {"value": 3}}}, units]}
    if echo:
        patch["answer"] = {"chose": "units"}
    _, findings = candidate_findings(snapshot, {"id": "candidate", "sets": {DECISION: patch}}, path)
    assert any(f.check == "C9d" and "#options/candidate/" in f.subject for f in findings), findings


@pytest.mark.parametrize("encoding", ["inline", "explicit", "mirrored"])
@pytest.mark.parametrize("path", ["direct", "preview"])
def test_projected_inspection_retains_reviewed_evidence(encoding, path, self_approving_candidate):
    """ogy-5rip: Direct and preview inspection bind reviewed five-day evidence."""
    snapshot, _, short = self_approving_candidate
    encoded_policy(snapshot, encoding)
    snapshot, _ = candidate_findings(snapshot, short, path)
    bound = binding_value(snapshot, DECISION, (), DECISION, "short")
    assert isinstance(bound, dict)
    assert [item.value("value") for item in Record(bound).records("effective") if item.value("path") == ["value"]] == [5]


@pytest.mark.parametrize("encoding", ["inline", "explicit", "mirrored"])
def test_standalone_projection_cannot_rewrite_its_approval(encoding, self_approving_candidate):
    """ogy-7mg4: Given reviewed five, check refuses a detached self-approving three-day projection."""
    snapshot, _, short = self_approving_candidate
    encoded_policy(snapshot, encoding)
    before = prescriptions(snapshot)
    projected = option_snapshot(snapshot, Record(short))
    assert prescriptions(projected) == before
    findings = tuple(check(projected))
    assert any(f.check == "C10a" and f.subject == "parameter/hold" for f in findings), findings
    assert Readiness(projected, "flow/launch", findings).exit_code == 1


@pytest.mark.parametrize("answers", ["inline", "explicit", "empty"])
def test_projected_option_cannot_approve_its_own_replacement(answers, self_approving_candidate):
    """ogy-dqfo A: A projected three-day option cannot rewrite its five-day approval."""
    snapshot, long, short = self_approving_candidate
    if answers != "inline":
        snapshot.answers = effective_answers(snapshot) if answers == "explicit" else ()
    unrelated_edit_preserves_answers(snapshot)
    decision = snapshot.entries[DECISION]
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


@pytest.mark.parametrize("path", ["direct", "preview"])
def test_self_approval_has_the_same_exact_finding(path, self_approving_candidate):
    """ogy-leym: Five-day evidence survives a candidate rewriting its approving option."""
    snapshot, long, short = self_approving_candidate
    unrelated_edit_preserves_answers(snapshot)
    if path == "direct":
        snapshot.entries[DECISION].write("options", [long, short])
        findings = tuple(check(snapshot))
    else:
        result = preview_batch(snapshot, [{"address": DECISION, "patch": {"options": [long, short]}}])
        assert result.snapshot is not None, result.findings
        snapshot, findings = result.snapshot, result.findings
    readiness = Readiness(snapshot, "flow/launch", findings)
    assert readiness.exit_code == 1, readiness.render()
    assert [(f.variant.value, f.subject, f.field_path) for f in findings if f.check == "C10a"] == [
        ("C10a.meaning-preservation", f"{DECISION}#options/short/parameter/hold", "value")
    ]


@pytest.mark.parametrize("change", ["new-field", "clear", "conflict"])
def test_direct_inline_approval_controls(change, self_approving_candidate):
    """ogy-leym: Preserve projected approval withdrawals and assignment conflicts."""
    snapshot, long, _ = self_approving_candidate
    unrelated_edit_preserves_answers(snapshot)
    if change == "new-field":
        snapshot.entries["parameter/hold"].write("value", {"days": 5})
        long["sets"] = {"parameter/hold": {"value": {"days": 5}}}
        patch = {
            "parameter/hold": {"value": {"hours": 3}},
            DECISION: {"options": [{"id": "long", "sets": {"parameter/hold": {"value": {"days": 5, "hours": 3}}}}]},
        }
    else:
        patch = {DECISION: {"answer": None if change == "clear" else {"chose": "other"}}}
    options = [long, {"id": "short", "sets": patch}]
    if change == "conflict":
        options.append({"id": "other", "sets": {"parameter/hold": {"value": 3}}})
        other = deepcopy(snapshot.entries[DECISION])
        other.write("id", "separate-policy")
        snapshot.entries["decision/separate-policy"] = other
    snapshot.entries[DECISION].write("options", options)
    findings = tuple(check(snapshot))
    rule = "C9d" if change == "conflict" else "C10a"
    assert any(f.check == rule and f.subject.startswith(f"{DECISION}#options/short/") for f in findings), findings


@pytest.mark.parametrize("inline", [False, True])
def test_unrelated_edit_preserves_pending_and_inactive_history(inline):
    """ogy-leym: Unrelated edits preserve history metadata and optional raw assent."""
    snapshot = shop()
    assert snapshot.answers is not None
    snapshot.answers += (
        EffectiveAnswer(
            "pending",
            DECISION,
            snapshot.entries[DECISION].options()[0],
            supersedes=(Supersession("five", "parameter/hold", (("value",),)),),
            effective=False,
        ),
    )
    if inline:
        snapshot.entries[DECISION].write("answer", {"chose": "long"})
    unrelated_edit_preserves_answers(snapshot)


def test_unrelated_edit_returns_equal_histories_across_encodings(self_approving_candidate):
    """ogy-leym: Equivalent inline, explicit and mirrored inputs return the same history."""
    snapshot, _, _ = self_approving_candidate
    history = deepcopy(effective_answers(snapshot))
    returned = []
    for encoding in ("inline", "explicit", "mirrored"):
        encoded = deepcopy(snapshot)
        if encoding != "inline":
            encoded.answers = history
        if encoding == "explicit":
            encoded.entries[DECISION].drop("answer")
        returned.append(unrelated_edit_preserves_answers(encoded).answers)
    assert returned == [history, history, history]


def test_outer_approval_failure_does_not_hide_scoped_inner_failure(self_approving_candidate):
    """ogy-leym A15: An out-of-scope baseline failure cannot mask a scoped projected failure."""
    snapshot, long, _ = self_approving_candidate
    remote = "parameter/remote"
    policy = "decision/remote-policy"
    snapshot.add(Record({"id": "remote", "kind": "parameter", "area": "shop", "because": [policy], "value": 5, "unit": "days"}))
    snapshot.add(Record({"id": "remote-problem", "kind": "pain", "area": "shop", "says": "Remote holds need a duration."}))
    approved: Value = {"id": "long", "sets": {remote: {"value": 5}}}
    snapshot.add(
        Record(
            {
                "id": "remote-policy",
                "kind": "decision",
                "area": "shop",
                "because": ["pain/remote-problem"],
                "uses": [remote],
                "options": [approved],
                "answer": {"chose": "long"},
            }
        )
    )
    snapshot.approval_claims += (ApprovalClaim(remote, (("value",),)),)
    initial = Readiness(snapshot, "flow/launch", tuple(check(snapshot)))
    assert not [f for f in initial.findings if not f.hint], initial.findings
    assert initial.exit_code == 0
    assert remote not in initial.paths
    assert policy not in initial.paths
    snapshot.entries[policy].write(
        "options",
        [
            approved,
            {
                "id": "outer",
                "sets": {
                    remote: {"value": 3},
                    policy: {"options": [{"id": "long", "sets": {remote: {"value": 3}}}]},
                    DECISION: {"options": [long, {"id": "inner", "sets": {remote: {"value": 4}}}]},
                },
            },
        ],
    )
    readiness = Readiness(snapshot, "flow/launch", tuple(check(snapshot)))
    outer = f"{policy}#options/outer/{remote}"
    inner = f"{policy}#options/outer/{DECISION}#options/inner/{remote}"
    assert readiness.exit_code == 1, readiness.render()
    assert readiness.result("approval") == "blocked"
    assert {(f.variant.value, f.subject, f.field_path) for f in readiness.findings if f.check == "C10a"} == {
        ("C10a.meaning-preservation", outer, "value"),
        ("C10a.meaning-preservation", inner, "value"),
    }
    assert inner in {f.subject for f in readiness.scoped}
    assert outer not in {f.subject for f in readiness.scoped}
