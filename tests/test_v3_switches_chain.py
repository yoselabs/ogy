"""Reviewed switch chains preserve their promised result (ogy-qma3 Astra replay)."""

import pytest
from tests.test_v3_answers import files
from tests.test_v3_mutations import inspected
from tests.test_v3_receipts import persist_snapshot, shop
from tests.test_v3_switches import LAYOUTS, choose

from ogy.v3.answers import answer_batch
from ogy.v3.assignments import effective_answers, prescriptions
from ogy.v3.cli import run
from ogy.v3.model import Record, Value
from ogy.v3.review_cards import review_cards
from ogy.v3.snapshot import load
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch


def patch(root, target, fields, *, operation="patch"):
    baseline = read_baseline(root)
    result = save_batch(root, baseline, inspected(baseline.snapshot, target, operation, fields))
    assert result.can_save, result.findings


def seed(root, snapshot):
    for area in ("shop", "work"):
        snapshot.add(Record({"kind": "area", "id": area, "area": area, "says": area}))
    persist_snapshot(root, snapshot)


def answer_choice(root, option, surface):
    if surface == "batch":
        result = choose(root, option)
        assert result.can_save, result.findings
    else:
        display = review_cards(load(root), ["decision/policy"])
        assert (
            run(
                [
                    "answer",
                    str(root),
                    "decision/policy",
                    option,
                    "--seen",
                    display.fingerprint,
                    "--said",
                    "Use the selected policy.",
                    "--by",
                    "owner",
                ]
            )
            == 0
        )


@LAYOUTS
@pytest.mark.parametrize("surface", ["batch", "cli"])
def test_independent_value_matching_older_answer_survives_omission(tmp_path, layout, surface):
    root = tmp_path / layout
    snapshot = shop()
    snapshot.entries["decision/policy"].write(
        "options",
        [
            {"id": "three", "sets": {"parameter/hold": {"value": 3}}},
            {"id": "weeks", "sets": {"parameter/hold": {"unit": "weeks"}}},
            {"id": "omit"},
        ],
    )
    seed(root, snapshot)
    for option in ("three", "weeks"):
        answer_choice(root, option, surface)
    patch(root, "parameter/hold", {"value": 3})
    display = review_cards(load(root), ["decision/policy"]).render()
    branch = display.split("  Option omit:")[1].split("  Question details:")[0]
    assert "reverted: parameter/hold.value: 3 -> 5" not in branch
    answer_choice(root, "omit", surface)
    snapshot = load(root)
    assert snapshot.entries["parameter/hold"].value("value") == 3
    assert snapshot.entries["parameter/hold"].text("unit") == "days"
    assert not snapshot.errors


@LAYOUTS
@pytest.mark.parametrize("surface", ["batch", "cli"])
def test_independently_repopulated_creation_survives_older_answer(tmp_path, layout, surface):
    root = tmp_path / layout
    snapshot = shop()
    options: list[Value] = [
        {"id": "create", "sets": {"parameter/fresh": {"area": "shop", "value": 3}}},
        {"id": "omit"},
    ]
    snapshot.entries["decision/policy"].write("options", options)
    seed(root, snapshot)
    answer_choice(root, "create", surface)
    patch(root, "decision/policy", {"options": [*options, {"id": "weeks", "sets": {"parameter/fresh": {"unit": "weeks"}}}]})
    answer_choice(root, "weeks", surface)
    assert not load(root).entries["parameter/fresh"].has("value")
    patch(root, "parameter/fresh", {"value": 3})
    answer_choice(root, "omit", surface)
    snapshot = load(root)
    assert "parameter/fresh" in snapshot.entries
    assert snapshot.entries["parameter/fresh"].value("value") == 3
    assert snapshot.entries["parameter/fresh"].text("area") == "shop"
    assert not snapshot.entries["parameter/fresh"].has("unit")
    assert "fresh" not in snapshot.reserved_ids
    assert not snapshot.errors


@LAYOUTS
@pytest.mark.parametrize("surface", ["batch", "cli"])
def test_independent_nested_value_matching_older_answer_survives_clear(tmp_path, layout, surface):
    root = tmp_path / layout
    seed(root, nested_shop())
    for option in ("set", "omit"):
        answer_choice(root, option, surface)
    patch(root, "decision/policy", {"proposal": {"why": "Chosen."}})
    for option in ("clear", "omit"):
        answer_choice(root, option, surface)
    snapshot = load(root)
    assert snapshot.entries["decision/policy"].value("proposal") == {"chose": "set", "why": "Chosen."}
    assert not snapshot.errors


def nested_shop():
    snapshot = shop()
    policy = snapshot.entries["decision/policy"]
    policy.write("proposal", {"chose": "set", "why": "Original."})
    policy.write(
        "options",
        [
            {"id": "clear", "sets": {"decision/policy": {"proposal": None}}},
            {"id": "set", "sets": {"decision/policy": {"proposal": {"why": "Chosen."}}}},
            {"id": "omit"},
        ],
    )
    return snapshot


def competing_shop(*, delegated=False, side=False):
    snapshot = shop()
    if delegated:
        snapshot.add(
            Record(
                {
                    "kind": "decision",
                    "id": "grant",
                    "area": "shop",
                    "options": [
                        {"id": "allow", "delegates": {"targets": ["area/shop"], "when": {"text": "Reversible changes."}}},
                    ],
                }
            )
        )
    policy = snapshot.entries["decision/policy"]
    policy.write(
        "options",
        [
            {"id": "three", "sets": {"parameter/hold": {"value": 3}}},
            {"id": "five", "sets": {"parameter/hold": {"value": 5}}},
            {"id": "weeks", "sets": {"parameter/hold": {"unit": "weeks"}}},
            {"id": "omit", **({"sets": {"parameter/side": {"value": 2}}} if side else {})},
        ],
    )
    snapshot.add(
        Record(
            {
                "kind": "decision",
                "id": "other",
                "area": "shop",
                "options": [
                    {"id": "keep", "sets": {"parameter/hold": {"value": 3, "says": "Keep three."}}},
                    {"id": "omit", **({"sets": {"parameter/side": {"says": "New."}}} if side else {})},
                ],
            }
        )
    )
    if side:
        snapshot.add(Record({"kind": "parameter", "id": "side", "area": "shop", "value": 1}))
    return snapshot


@LAYOUTS
def test_compatible_survivor_is_included_in_reviewed_omission(tmp_path, layout):
    root = tmp_path / layout
    seed(root, competing_shop())
    assert choose(root, "three").can_save
    assert choose(root, "keep", decision="decision/other").can_save
    display = review_cards(load(root), ["decision/policy"])
    assert "parameter/hold.value: 3 -> 5" not in display.render().split("  Option omit:")[1]
    result = choose(root, "omit")
    assert result.can_save, result.findings
    snapshot = load(root)
    assert snapshot.entries["parameter/hold"].value("value") == 3
    answer = next(a for a in effective_answers(snapshot) if a.decision == "decision/policy")
    assert snapshot.history.events[answer.id].child("receipt").text("meaning") == display.fingerprint


@LAYOUTS
def test_delegated_compatible_survivor_is_included_in_owner_reviewed_weeks(tmp_path, layout):
    root = tmp_path / layout
    seed(root, competing_shop(delegated=True))
    assert choose(root, "allow", decision="decision/grant").can_save
    permission = next(a.id for a in effective_answers(load(root)) if a.decision == "decision/grant")
    assert choose(root, "three").can_save
    display = review_cards(load(root), ["decision/other"])
    result = answer_batch(
        root, [{"decision": "decision/other", "option": "keep"}], display.fingerprint, said="Keep three.", by="agent", delegated=permission
    )
    assert result.can_save, result.findings
    display = review_cards(load(root), ["decision/policy"])
    result = choose(root, "weeks")
    assert result.can_save, result.findings
    snapshot = load(root)
    assert snapshot.entries["parameter/hold"].value("value") == 3
    assert snapshot.entries["parameter/hold"].value("unit") == "weeks"
    answer = next(a for a in effective_answers(snapshot) if a.decision == "decision/policy")
    assert snapshot.history.events[answer.id].child("receipt").text("meaning") == display.fingerprint


@LAYOUTS
def test_withdrawn_competitors_cannot_lose_restoration_after_inspected_edit(tmp_path, layout):
    root = tmp_path / layout
    seed(root, competing_shop(side=True))
    assert choose(root, "three").can_save
    assert choose(root, "keep", decision="decision/other").can_save
    before = files(root)
    result = choose(root, "omit")
    if not result.can_save:
        assert any("switch effective result differs from reviewed after-image" in f.text for f in result.findings)
        assert files(root) == before
        return
    patch(root, "parameter/hold", {"unit": "calendar days"})
    assert choose(root, "omit", decision="decision/other").can_save
    snapshot = load(root)
    assert not any(item.target == "parameter/hold" for item in prescriptions(snapshot))
    assert snapshot.entries["parameter/hold"].value("value") == 5


@LAYOUTS
def test_ancestor_null_then_sparse_set_then_omit_restores_full_baseline(tmp_path, layout):
    root = tmp_path / layout
    seed(root, nested_shop())
    for option in ("clear", "set", "omit"):
        result = choose(root, option)
        assert result.can_save, result.findings
    assert load(root).entries["decision/policy"].value("proposal") == {"chose": "set", "why": "Original."}


@LAYOUTS
def test_ancestor_null_chain_preserves_independent_reviewed_baseline(tmp_path, layout):
    root = tmp_path / layout
    seed(root, nested_shop())
    assert choose(root, "omit").can_save
    patch(root, "decision/policy", {"proposal": {"why": "Independent."}})
    for option in ("clear", "set", "omit"):
        before = files(root)
        result = choose(root, option)
        if not result.can_save:
            assert files(root) == before
            return
    assert load(root).entries["decision/policy"].value("proposal") == {"chose": "set", "why": "Independent."}


@LAYOUTS
def test_sparse_set_then_independent_descendants_then_clear_omit(tmp_path, layout):
    root = tmp_path / layout
    seed(root, nested_shop())
    assert choose(root, "set").can_save
    patch(root, "decision/policy", {"proposal": {"chose": "omit", "heard": "New input."}})
    for option in ("clear", "omit"):
        result = choose(root, option)
        assert result.can_save, result.findings
    assert load(root).entries["decision/policy"].value("proposal") == {
        "chose": "omit",
        "why": "Original.",
        "heard": "New input.",
    }


@LAYOUTS
def test_creation_reversed_after_sparse_sibling_reserves_original_absence(tmp_path, layout):
    root = tmp_path / layout
    snapshot = shop()
    snapshot.entries["decision/policy"].write(
        "options",
        [
            {"id": "create", "sets": {"parameter/fresh": {"area": "shop", "value": 3}}},
            {"id": "omit"},
        ],
    )
    seed(root, snapshot)
    assert choose(root, "create").can_save
    patch(
        root,
        "decision/policy",
        {
            "options": [
                {"id": "create", "sets": {"parameter/fresh": {"area": "shop", "value": 3}}},
                {"id": "seven", "sets": {"parameter/fresh": {"value": 7}}},
                {"id": "omit"},
            ]
        },
    )
    for option in ("seven", "omit"):
        result = choose(root, option)
        assert result.can_save, result.findings
    snapshot = load(root)
    assert "parameter/fresh" not in snapshot.entries
    assert snapshot.reserved_ids == frozenset({"fresh"})
    assert not snapshot.errors


@LAYOUTS
def test_card_after_creation_move_and_omission_has_one_placement(tmp_path, layout):
    root = tmp_path / layout
    snapshot = shop()
    snapshot.entries["decision/policy"].write(
        "options",
        [
            {"id": "create", "sets": {"parameter/fresh": {"area": "work", "value": 3}}},
            {"id": "omit"},
        ],
    )
    seed(root, snapshot)
    assert choose(root, "create").can_save
    patch(root, "parameter/fresh", {"area": "shop"}, operation="move")
    assert choose(root, "omit").can_save
    display = review_cards(load(root), ["decision/policy"]).render()
    assert 'parameter/fresh.area: "shop" -> "work"' not in display
    assert "Switch unavailable: sibling option would move placement" in display


@LAYOUTS
def test_card_empty_mapping_uses_transition_result(tmp_path, layout):
    root = tmp_path / layout
    snapshot = nested_shop()
    snapshot.entries["decision/policy"].write(
        "options",
        [
            {"id": "set", "sets": {"decision/policy": {"proposal": {"why": "Alternative."}}}},
            {"id": "empty", "sets": {"decision/policy": {"proposal": {}}}},
        ],
    )
    seed(root, snapshot)
    assert choose(root, "set").can_save
    display = review_cards(load(root), ["decision/policy"]).render()
    branch = display.split("  Option empty:")[1].split("  Question details:")[0]
    assert "proposal: unchanged" not in branch
    assert '"Original."' in branch
    assert choose(root, "empty").can_save
    assert load(root).entries["decision/policy"].value("proposal") == {"chose": "set", "why": "Original."}
