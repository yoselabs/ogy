"""Mapping presence survives reviewed predecessor chains (ogy-xnsw0)."""

import pytest
from tests.test_v3_receipts import shop
from tests.test_v3_switches import LAYOUTS
from tests.test_v3_switches_chain import answer_choice, nested_shop, patch, seed
from tests.test_v3_switches_leaf import assert_omission

from ogy.v3.model import Record, Value, record_data
from ogy.v3.snapshot import load
from ogy.v3.values import Unresolved


@LAYOUTS
@pytest.mark.parametrize("surface", ["batch", "cli"])
@pytest.mark.parametrize("created", [False, True])
@pytest.mark.parametrize("extra", [False, True])
def test_independently_added_empty_fact_keeps_presence_and_identity(tmp_path, layout, surface, created, extra):
    # Given a rewrite of an existing or answer-created term, with no facts.
    root = tmp_path / layout
    snapshot = shop()
    if not created:
        snapshot.add(Record({"kind": "term", "id": "animal", "area": "shop", "says": "Old."}))
    rewrite: dict[str, Value] = {"says": "New."}
    if created:
        rewrite["area"] = "shop"
    options: list[Value] = [{"id": "rewrite", "sets": {"term/animal": rewrite}}, {"id": "omit"}]
    snapshot.entries["decision/policy"].write("options", options)
    seed(root, snapshot)
    answer_choice(root, "rewrite", surface)
    if extra:
        options.append({"id": "ask", "sets": {"term/animal": {"says": "Again."}}})
        patch(root, "decision/policy", {"options": options})
        answer_choice(root, "ask", surface)
    # When an inspected put adds an empty fact and the owner omits the rewrite.
    patch(root, "term/animal", {"facts": {"name": {}}})
    assert_omission(
        root,
        surface,
        "term/animal",
        {("facts", "name"): {}, ("says",): Unresolved.MISSING if created else "Old."},
    )
    # Then both identities remain usable, including a later description of the fact.
    snapshot = load(root)
    assert "animal" not in snapshot.reserved_ids
    assert ("term/animal#facts", "name") not in snapshot.reserved_parts
    patch(root, "term/animal", {"facts": {"name": {"says": "Its name."}}})
    assert load(root).entries["term/animal"].child("facts").child("name").text("says") == "Its name."


@LAYOUTS
@pytest.mark.parametrize("surface", ["batch", "cli"])
@pytest.mark.parametrize("extra", [False, True])
def test_independently_deleted_proposal_stays_absent_across_older_clear(tmp_path, layout, surface, extra):
    # Given clear then ask, which restores the original populated proposal.
    root = tmp_path / layout
    snapshot = nested_shop()
    options = [record_data(option) for option in snapshot.entries["decision/policy"].options()]
    extended: list[Value] = [*options, {"id": "ask", "sets": {"decision/policy": {"says": "Ask."}}}]
    extended.append({"id": "again", "sets": {"decision/policy": {"says": "Ask again."}}})
    snapshot.entries["decision/policy"].write("options", extended)
    seed(root, snapshot)
    for option in ("clear", "ask"):
        answer_choice(root, option, surface)
    assert load(root).entries["decision/policy"].value("proposal") == {"chose": "set", "why": "Original."}
    if extra:
        answer_choice(root, "again", surface)
    # When an inspected put deletes the proposal, omission must keep it absent.
    patch(root, "decision/policy", {"proposal": None})
    assert_omission(root, surface, "decision/policy", {("proposal",): Unresolved.MISSING})
    assert "policy" not in load(root).reserved_ids


@LAYOUTS
@pytest.mark.parametrize("surface", ["batch", "cli"])
@pytest.mark.parametrize("present", [False, True])
def test_mapping_presence_genuinely_reverts_without_independent_edit(tmp_path, layout, surface, present):
    # Given an empty mapping whose presence is changed only by the answer.
    root = tmp_path / layout
    snapshot = shop()
    snapshot.add(Record({"kind": "term", "id": "animal", "area": "shop"}))
    if present:
        snapshot.entries["term/animal"].write("facts", {})
    snapshot.entries["decision/policy"].write(
        "options",
        [{"id": "rewrite", "sets": {"term/animal": {"facts": None if present else {}}}}, {"id": "omit"}],
    )
    seed(root, snapshot)
    answer_choice(root, "rewrite", surface)
    # When omitted, presence reverts to the baseline in card, seal and reload.
    assert_omission(root, surface, "term/animal", {("facts",): {} if present else Unresolved.MISSING})
    snapshot = load(root)
    assert "animal" not in snapshot.reserved_ids
    assert not snapshot.reserved_parts
