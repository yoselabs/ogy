"""Independent emptying and deletion stop older answers (ogy-xnsw0r2)."""

import pytest
from tests.test_v3_receipts import shop
from tests.test_v3_switches import LAYOUTS
from tests.test_v3_switches_chain import answer_choice, patch, seed
from tests.test_v3_switches_leaf import assert_omission

from ogy.v3.model import Record, Value
from ogy.v3.snapshot import load
from ogy.v3.values import Unresolved


@LAYOUTS
@pytest.mark.parametrize("surface", ["batch", "cli"])
@pytest.mark.parametrize("created", [False, True])
def test_independently_emptied_answer_fact_survives(tmp_path, layout, surface, created):
    root = tmp_path / layout
    snapshot = shop()
    if not created:
        snapshot.add(Record({"kind": "term", "id": "animal", "area": "shop"}))
    add: dict[str, Value] = {"facts": {"name": {}}}
    if created:
        add["area"] = "shop"
    options: list[Value] = [{"id": "add", "sets": {"term/animal": add}}, {"id": "omit"}]
    ask: Value = {"id": "ask", "sets": {"term/animal": {"says": "Ask."}}}
    if not created:
        options.append(ask)
    snapshot.entries["decision/policy"].write("options", options)
    seed(root, snapshot)
    answer_choice(root, "add", surface)
    patch(root, "term/animal", {"facts": {"name": {"says": "Independent."}}})
    if created:
        options.append(ask)
        patch(root, "decision/policy", {"options": options})
    answer_choice(root, "ask", surface)
    patch(root, "term/animal", {"facts": {"name": {"says": None}}})
    assert_omission(root, surface, "term/animal", {("facts", "name"): {}})
    snapshot = load(root)
    assert snapshot.entries["term/animal"].value("facts") == {"name": {}}
    assert "animal" not in snapshot.reserved_ids
    assert ("term/animal#facts", "name") not in snapshot.reserved_parts
    patch(root, "term/animal", {"facts": {"name": {"says": "Still usable."}}})
    assert load(root).entries["term/animal"].child("facts").child("name").text("says") == "Still usable."


@LAYOUTS
@pytest.mark.parametrize("surface", ["batch", "cli"])
@pytest.mark.parametrize("populated", [False, True])
@pytest.mark.parametrize("extra", [False, True])
def test_independent_proposal_deletion_survives_temporary_descendant(tmp_path, layout, surface, populated, extra):
    root = tmp_path / layout
    snapshot = shop()
    policy = snapshot.entries["decision/policy"]
    policy.write("proposal", {"chose": "set", "why": "Original."} if populated else {})
    policy.write(
        "options",
        [
            {"id": "set", "sets": {"decision/policy": {"proposal": {"heard": "Added."} if populated else {"why": "Chosen."}}}},
            {"id": "ask", "sets": {"decision/policy": {"says": "Ask."}}},
            {"id": "again", "sets": {"decision/policy": {"says": "Ask again."}}},
            {"id": "omit"},
        ],
    )
    seed(root, snapshot)
    for option in ("set", "ask", "again") if extra else ("set", "ask"):
        answer_choice(root, option, surface)
    patch(root, "decision/policy", {"proposal": None})
    assert_omission(root, surface, "decision/policy", {("proposal",): Unresolved.MISSING})
    assert "policy" not in load(root).reserved_ids
