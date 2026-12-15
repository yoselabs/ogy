"""Leaf edits and absences survive reviewed predecessor chains (ogy-xnsw0)."""

import pytest
from tests.test_v3_receipts import shop
from tests.test_v3_switches import LAYOUTS
from tests.test_v3_switches_chain import answer_choice, patch, seed

from ogy.v3.assignments import effective_answers, prescriptions
from ogy.v3.model import Record, Value, record_data
from ogy.v3.readiness import exact
from ogy.v3.review_cards import review_cards
from ogy.v3.snapshot import load
from ogy.v3.transitions import at
from ogy.v3.values import Unresolved


def assert_omission(root, surface, target, expected):
    """The reviewed leaf results, published content and sealed account agree."""
    before = load(root)
    display = review_cards(before, ["decision/policy"])
    branch = display.render().split("  Option omit:")[1].split("  Option ")[0].split("  Question details:")[0]
    for path, value in expected.items():
        old = at(record_data(before.entries[target]), path)
        location = target + "." + ".".join(path)
        if old is Unresolved.MISSING and value is Unresolved.MISSING:
            assert not any(f"{location}:" in line and "absent -> absent" not in line for line in branch.splitlines())
        else:
            assert f"{location}: {exact(old)} -> {exact(value)}" in branch
    answer_choice(root, "omit", surface)
    snapshot = load(root)
    assert not snapshot.errors
    live = record_data(snapshot.entries[target])
    for path, value in expected.items():
        assert at(live, path) == value
    answer = next(a for a in effective_answers(snapshot) if a.decision == "decision/policy")
    event = snapshot.history.events[answer.id]
    assert event.child("receipt").text("meaning") == display.fingerprint
    ref = event.child("after").text(target)
    assert snapshot.history.resolve(target, ref, snapshot.entries) == live
    assert not any(item.target == target for item in prescriptions(snapshot))
    assert snapshot.entries[target].text("area") == "shop"
    assert snapshot.entries[target].text("id") not in snapshot.reserved_ids


def nested_target(target):
    snapshot = shop()
    if target != "decision/policy":
        snapshot.add(Record({"kind": "decision", "id": "other", "area": "shop", "options": [{"id": "set"}, {"id": "omit"}]}))
    snapshot.entries[target].write("proposal", {"chose": "set", "why": "Original."})
    snapshot.entries["decision/policy"].write(
        "options",
        [
            {"id": "clear", "sets": {target: {"proposal": None}}},
            {"id": "set", "sets": {target: {"proposal": {"why": "Chosen."}}}},
            {"id": "omit"},
        ],
    )
    return snapshot


@LAYOUTS
@pytest.mark.parametrize("surface", ["batch", "cli"])
def test_scalar_independent_absence_matching_older_after_image(tmp_path, layout, surface):
    root = tmp_path / layout
    snapshot = shop()
    snapshot.entries["decision/policy"].write(
        "options",
        [
            {"id": "clear", "sets": {"parameter/hold": {"value": None}}},
            {"id": "weeks", "sets": {"parameter/hold": {"unit": "weeks"}}},
            {"id": "omit"},
        ],
    )
    seed(root, snapshot)
    for option in ("clear", "weeks"):
        answer_choice(root, option, surface)
    patch(root, "parameter/hold", {"value": None})
    assert_omission(root, surface, "parameter/hold", {("value",): Unresolved.MISSING, ("unit",): "days"})


@LAYOUTS
@pytest.mark.parametrize("surface", ["batch", "cli"])
@pytest.mark.parametrize("target", ["decision/policy", "decision/other"])
@pytest.mark.parametrize("field", ["chose", "why"])
def test_nested_independent_deletion_matching_older_absence(tmp_path, layout, surface, target, field):
    root = tmp_path / layout
    snapshot = nested_target(target)
    if field == "why":
        snapshot.entries["decision/policy"].write(
            "options",
            [
                {"id": "clear", "sets": {target: {"proposal": {"why": None}}}},
                {"id": "set", "sets": {target: {"proposal": {"chose": "omit"}}}},
                {"id": "omit"},
            ],
        )
    seed(root, snapshot)
    for option in ("clear", "set"):
        answer_choice(root, option, surface)
    patch(root, target, {"proposal": {field: None}})
    expected: dict[tuple[str, ...], Value] = {("proposal", "chose"): "set", ("proposal", "why"): "Original."}
    expected["proposal", field] = Unresolved.MISSING
    assert_omission(root, surface, target, expected)


@LAYOUTS
@pytest.mark.parametrize("surface", ["batch", "cli"])
@pytest.mark.parametrize("target", ["decision/policy", "decision/other"])
@pytest.mark.parametrize("edit", [("heard", "New input."), ("chose", "omit")])
def test_partial_mapping_restores_baseline_siblings_across_ancestor_absence(tmp_path, layout, surface, target, edit):
    field, value = edit
    root = tmp_path / layout
    seed(root, nested_target(target))
    answer_choice(root, "omit", surface)
    patch(root, target, {"proposal": {"why": "Independent."}})
    for option in ("clear", "set"):
        answer_choice(root, option, surface)
    patch(root, target, {"proposal": {field: value}})
    expected = {("proposal", "chose"): "set", ("proposal", "why"): "Independent."}
    expected["proposal", field] = value
    assert_omission(root, surface, target, expected)


@LAYOUTS
@pytest.mark.parametrize("surface", ["batch", "cli"])
@pytest.mark.parametrize("independent", [None, 3])
def test_answer_created_entry_keeps_independent_deletion_and_edit(tmp_path, layout, surface, independent):
    root = tmp_path / layout
    snapshot = shop()
    options: list[Value] = [
        {"id": "create", "sets": {"parameter/fresh": {"area": "shop", "value": 3}}},
        {"id": "omit"},
    ]
    snapshot.entries["decision/policy"].write("options", options)
    seed(root, snapshot)
    answer_choice(root, "create", surface)
    options.extend(
        [
            {"id": "weeks", "sets": {"parameter/fresh": {"unit": "weeks"}}},
            {"id": "clear", "sets": {"parameter/fresh": {"value": None}}},
        ]
    )
    patch(root, "decision/policy", {"options": options})
    answer_choice(root, "weeks", surface)
    patch(root, "parameter/fresh", {"value": 3, "says": "Independent description."})
    for option in ("clear", "weeks"):
        answer_choice(root, option, surface)
    patch(root, "parameter/fresh", {"value": independent})
    assert_omission(
        root,
        surface,
        "parameter/fresh",
        {
            ("value",): Unresolved.MISSING if independent is None else independent,
            ("says",): "Independent description.",
            ("unit",): Unresolved.MISSING,
        },
    )
