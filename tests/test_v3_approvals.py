"""Claimed meaning versus effective answer snapshots (ogy-iyeb)."""

from dataclasses import replace
lazy from pathlib import Path

import any_yaml
import pytest

from ogy.v3.cli import check, plain_check
from ogy.v3.model import ApprovalClaim, EffectiveAnswer, Record, Supersession, Value, parse_fields
from ogy.v3.snapshot import Snapshot, load
from ogy.v3.values import FillValue


@pytest.mark.parametrize("field", ["says", "label"])
def test_literal_unknown_prose_keeps_identical_approval(tmp_path: Path, field: str) -> None:
    """ogy-iyeb: Given loaded unknown prose, identical effective content is approved."""
    (tmp_path / "decision").mkdir()
    content: dict[str, Value] = {"kind": "decision", "id": "policy", "area": "shop"}
    patch: dict[str, Value] = {field: "unknown"} if field == "says" else {"options": [{"id": "keep", "label": "unknown"}]}
    content.update(patch)
    (tmp_path / "decision/policy.yml").write_text(any_yaml.dump(content))
    snapshot = load(tmp_path)
    assert not snapshot.errors
    entry = snapshot.entries["decision/policy"]
    prose = entry if field == "says" else entry.records("options")[0]
    assert prose.text(field) == "unknown"
    snapshot.answers = (EffectiveAnswer("a", "decision/approval", Record({"sets": {"decision/policy": patch}})),)
    snapshot.approval_claims = (ApprovalClaim("decision/policy", (("says",) if field == "says" else ("options",),)),)
    assert not any(f.check == "C10a" for f in plain_check(snapshot))


def shop(
    value: Value = 5,
    *,
    approved: bool = True,
    pending: bool = False,
    fields: tuple[tuple[str, ...], ...] = (("value",),),
) -> Snapshot:
    snapshot = Snapshot()
    snapshot.add(Record({"kind": "parameter", "id": "hold", "area": "shop", "value": value, "unit": "days"}))
    snapshot.add(
        Record(
            {
                "kind": "decision",
                "id": "policy",
                "area": "shop",
                "options": [{"id": "three", "sets": {"parameter/hold": {"value": 3}}}],
                "proposal": {"chose": "three"},
            }
        )
    )
    snapshot.answers = (
        EffectiveAnswer("five", "decision/policy", Record({"id": "five", "sets": {"parameter/hold": {"value": 5}}}), effective=approved),
    )
    if pending:
        snapshot.answers += (
            EffectiveAnswer("three", "decision/policy", Record({"id": "three", "sets": {"parameter/hold": {"value": 3}}}), effective=False),
        )
    snapshot.approval_claims = (ApprovalClaim("parameter/hold", fields),)
    return snapshot


@pytest.mark.parametrize(
    "value,approved,pending,expected",
    [(5, True, True, None), (3, True, True, "C10a.meaning-preservation"), (5, False, False, "C10a.missing-approval")],
)
def test_claim_needs_matching_effective_approval(value: Value, approved: bool, pending: bool, expected: str | None) -> None:
    """Given five approved and three pending, only five may be claimed approved."""
    findings = [f for f in plain_check(shop(value, approved=approved, pending=pending)) if f.check == "C10a"]
    assert [f.variant.value for f in findings] == ([] if expected is None else [expected])
    for finding in findings:
        assert finding.category == "approval" and finding.responsible_party == "owner"
        assert finding.next_action.startswith("ask:")
        assert finding.subject == "parameter/hold" and finding.occurrence == ("value",)
        assert replace(finding, text="Different wording").identity == finding.identity


def test_unclaimed_draft_does_not_need_approval() -> None:
    snapshot = shop(3, approved=False)
    snapshot.approval_claims = ()
    assert not any(f.check == "C10a" for f in check(snapshot))


def test_pending_proposal_cannot_approve_itself() -> None:
    snapshot = shop(3, approved=False, pending=True)
    assert [f.variant.value for f in plain_check(snapshot) if f.check == "C10a"] == ["C10a.missing-approval"]


def test_option_projection_diffs_claim_against_parent() -> None:
    snapshot = shop(pending=True)
    findings = [f for f in check(snapshot) if f.check == "C10a"]
    assert len(findings) == 1
    assert findings[0].subject == "decision/policy#options/three/parameter/hold"
    assert findings[0].occurrence == ("value",)
    snapshot.entries["parameter/hold"] = snapshot.entries["parameter/hold"].patched(Record({"value": 3}))
    findings = [f for f in check(snapshot) if f.check == "C10a"]
    assert len(findings) == 1 and findings[0].subject == "parameter/hold"


def test_supersession_uses_only_surviving_effective_prescriptions() -> None:
    snapshot = shop(3)
    snapshot.answers = (
        *(snapshot.answers or ()),
        EffectiveAnswer(
            "three",
            "decision/new",
            Record({"sets": {"parameter/hold": {"value": 3}}}),
            (Supersession("five", "parameter/hold", (("value",),)),),
        ),
    )
    assert not any(f.check == "C10a" for f in plain_check(snapshot))


@pytest.mark.parametrize(
    "approved,current,expected",
    [
        (True, 1, "C10a.meaning-preservation"),
        ([1, 2], [2, 1], "C10a.meaning-preservation"),
        ("unknown", "unknown", "C10a.missing-approval"),
        (["unknown"], ["unknown"], "C10a.missing-approval"),
        (FillValue("days"), FillValue("days"), "C10a.missing-approval"),
        ([FillValue("days")], [FillValue("days")], "C10a.missing-approval"),
        (None, None, None),
        ({"a": 5}, {"a": 3}, "C10a.meaning-preservation"),
        ({"a": 5}, {}, "C10a.meaning-preservation"),
    ],
)
def test_typed_nested_values_and_removals(approved: Value, current: Value, expected: str | None) -> None:
    snapshot = shop(current)
    snapshot.answers = (EffectiveAnswer("a", "decision/policy", Record({"sets": {"parameter/hold": {"value": approved}}})),)
    if current is None:
        snapshot.entries["parameter/hold"] = snapshot.entries["parameter/hold"].patched(Record({"value": None}))
    findings = [f for f in plain_check(snapshot) if f.check == "C10a"]
    assert [f.variant.value for f in findings] == ([] if expected is None else [expected])
    if isinstance(approved, dict):
        assert findings[0].occurrence == ("value", "a")


def test_unapproved_field_is_not_covered_by_another_fields_approval() -> None:
    snapshot = shop(fields=(("unit",),))
    assert [f.variant.value for f in plain_check(snapshot) if f.check == "C10a"] == ["C10a.missing-approval"]


def test_approved_field_removal_requires_absence() -> None:
    snapshot = shop(None)
    snapshot.answers = (EffectiveAnswer("remove", "decision/policy", Record({"sets": {"parameter/hold": {"value": None}}})),)
    assert [f.variant.value for f in plain_check(snapshot) if f.check == "C10a"] == ["C10a.meaning-preservation"]


@pytest.mark.parametrize("exists", [False, True])
def test_approved_whole_target_removal(exists: bool) -> None:
    snapshot = shop(fields=((),))
    snapshot.answers = (EffectiveAnswer("remove", "decision/policy", Record({"sets": {"parameter/hold": None}})),)
    if not exists:
        snapshot.entries.pop("parameter/hold")
    findings = [f for f in plain_check(snapshot) if f.check == "C10a"]
    assert bool(findings) == exists
    if exists:
        assert any(f.variant.value == "C10a.meaning-preservation" and f.occurrence == () for f in findings)


def test_pending_supersession_does_not_erase_existing_approval() -> None:
    snapshot = shop(pending=True)
    assert snapshot.answers is not None
    old, pending = snapshot.answers
    snapshot.answers = (old, replace(pending, supersedes=(Supersession("five", "parameter/hold", ((),)),)))
    assert not any(f.check == "C10a" for f in plain_check(snapshot))


@pytest.mark.parametrize("fields,expected", [((("value",),), []), (((),), ["unit"])])
def test_partial_supersession_bounds_approved_fields(fields: tuple[tuple[str, ...], ...], expected: list[str]) -> None:
    snapshot = shop(3, fields=(("value",), ("unit",)))
    snapshot.answers = (
        EffectiveAnswer("five", "decision/five", Record({"sets": {"parameter/hold": {"value": 5, "unit": "days"}}})),
        EffectiveAnswer(
            "three", "decision/three", Record({"sets": {"parameter/hold": {"value": 3}}}), (Supersession("five", "parameter/hold", fields),)
        ),
    )
    findings = [f for f in plain_check(snapshot) if f.check == "C10a"]
    assert [f.field_path for f in findings] == expected
    assert all(f.variant.value == "C10a.missing-approval" for f in findings)


@pytest.mark.parametrize("reverse", [False, True])
def test_approval_in_cycle_keeps_both_effective_meanings(reverse: bool) -> None:
    snapshot = shop()
    snapshot.answers = (
        EffectiveAnswer(
            "five",
            "decision/five",
            Record({"sets": {"parameter/hold": {"value": 5}}}),
            (Supersession("three", "parameter/hold", (("value",),)),),
        ),
        EffectiveAnswer(
            "three",
            "decision/three",
            Record({"sets": {"parameter/hold": {"value": 3}}}),
            (Supersession("five", "parameter/hold", (("value",),)),),
        ),
    )
    if reverse:
        snapshot.answers = tuple(reversed(snapshot.answers))
    findings = [f for f in plain_check(snapshot) if f.check == "C10a"]
    assert len(findings) == 1 and findings[0].variant.value == "C10a.meaning-preservation"
    assert {"decision/five", "decision/three"} <= set(findings[0].addresses)


@pytest.mark.parametrize("pick", [None, "unknown"])
def test_unknown_option_cannot_establish_approval(pick: str | None) -> None:
    """ogy-oh0h: Given a reserved option, an absent or unknown pick grants nothing."""
    snapshot = shop()
    snapshot.answers = None
    snapshot.entries["decision/policy"] = Record(
        parse_fields(
            {
                "kind": "decision",
                "id": "policy",
                "area": "shop",
                "options": [{"id": "unknown", "sets": {"parameter/hold": {"value": 5}}}],
                "answer": {} if pick is None else {"chose": pick},
            },
            "decision",
        )
    )
    assert [f.variant.value for f in plain_check(snapshot) if f.check == "C10a"] == ["C10a.missing-approval"]


@pytest.mark.parametrize("approved,rewritten", [(1, True), (True, 1), (1, 1.0)])
def test_type_only_option_rewrite_checks_child(approved: Value, rewritten: Value) -> None:
    """ogy-oxop: Given a nested rewrite of only literal type, check the new child."""
    snapshot = shop(approved)
    snapshot.answers = (EffectiveAnswer("a", "decision/policy", Record({"sets": {"parameter/hold": {"value": approved}}})),)
    inner: dict[str, Value] = {"id": "same", "sets": {"parameter/hold": {"value": approved}}}
    siblings: list[Value] = [
        {"id": "keep", "sets": {"parameter/hold": {"value": approved}}},
        {"id": "self", "sets": {"decision/policy": {"says": "Keep the policy."}}},
    ]
    snapshot.entries["decision/policy"] = Record({"kind": "decision", "id": "policy", "area": "shop", "options": [inner, *siblings]})
    snapshot.add(
        Record(
            {
                "kind": "decision",
                "id": "outer",
                "area": "shop",
                "options": [
                    {
                        "id": "rewrite",
                        "sets": {
                            "decision/policy": {
                                "options": [
                                    {"id": "same", "sets": {"parameter/hold": {"value": rewritten}}},
                                    *siblings,
                                ]
                            }
                        },
                    }
                ],
            }
        )
    )
    findings = [f for f in check(snapshot) if f.check == "C10a"]
    assert len(findings) == 1
    assert findings[0].subject == "decision/outer#options/rewrite/decision/policy#options/same/parameter/hold"


def test_claim_on_superseded_decision_pick_fails() -> None:
    """Given a superseded answer.chose prescription, the raw old pick proves nothing."""
    snapshot = shop()
    snapshot.entries["decision/policy"] = snapshot.entries["decision/policy"].patched(Record({"answer": {"chose": "five"}}))
    snapshot.answers = (
        EffectiveAnswer("old", "decision/old", Record({"sets": {"decision/policy": {"answer": {"chose": "five"}}}})),
        EffectiveAnswer(
            "new",
            "decision/new",
            Record({"sets": {"decision/policy": {"answer": {"chose": "three"}}}}),
            (Supersession("old", "decision/policy", (("answer", "chose"),)),),
        ),
    )
    snapshot.approval_claims = (ApprovalClaim("decision/policy", (("answer", "chose"),)),)
    assert [f.variant.value for f in plain_check(snapshot) if f.check == "C10a"] == ["C10a.meaning-preservation"]
