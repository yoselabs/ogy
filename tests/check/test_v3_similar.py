"""Orphaned entries (C4d), pairs that set the same values (C8b) and similar decisions shown on put."""

import json

from ogy.adapters.cli_put import preview_command
from ogy.adapters.command_output import Out
from ogy.check.checks import check
from ogy.check.orphans import check_orphans
from ogy.check.similar import check_same_sets, same_sets_pairs, similar_decisions
from ogy.entries.model import Record
from ogy.storage.snapshot import Snapshot

SET = {"term/cart": {"says": "A basket of items."}}


def decision(identity, options, *, area="shop", says="Q?", because=("pain/slip",)):
    return Record({"kind": "decision", "id": identity, "area": area, "says": says, "because": list(because), "options": options})


def build(*entries):
    snapshot = Snapshot()
    snapshot.add(Record({"kind": "pain", "id": "slip", "area": "shop"}))
    for entry in entries:
        snapshot.add(entry)
    return snapshot


def orphans(snapshot):
    return {f.subject: f.text for f in check_orphans(snapshot)}


def test_entry_citing_a_withdrawn_target_only_is_flagged(monkeypatch):
    monkeypatch.setattr("ogy.check.orphans.removed_identities", lambda *_: (frozenset({"gone"}), frozenset()))
    found = orphans(build(decision("lone", [{"id": "a", "label": "a"}], because=("decision/gone",))))
    assert "decision/gone (withdrawn)" in found["decision/lone"]


def test_never_existing_target_is_a_broken_link_not_an_orphan():
    assert orphans(build(decision("lone", [{"id": "a", "label": "a"}], because=("decision/typo",)))) == {}


def test_entry_with_one_live_reason_is_not_flagged():
    snapshot = build(decision("kept", [{"id": "a", "label": "a"}], because=("decision/gone", "pain/slip")))
    assert orphans(snapshot) == {}


def test_entry_citing_a_dropped_decision_only_is_flagged(monkeypatch):
    snapshot = build(
        decision("old", [{"id": "drop", "label": "drop"}, {"id": "keep", "label": "keep"}]),
        decision("child", [{"id": "a", "label": "a"}], because=("decision/old",)),
        decision("fine", [{"id": "a", "label": "a"}], because=("decision/old", "pain/slip")),
    )
    monkeypatch.setattr("ogy.check.orphans.dropped_decisions", lambda _snapshot: {"decision/old"})
    found = orphans(snapshot)
    assert set(found) == {"decision/child"}
    assert "decision/old (dropped)" in found["decision/child"]


def test_dropped_decision_is_not_itself_flagged(monkeypatch):
    snapshot = build(
        decision("old", [{"id": "drop", "label": "drop"}]),
        decision("older", [{"id": "drop", "label": "drop"}], because=("decision/old",)),
    )
    monkeypatch.setattr("ogy.check.orphans.dropped_decisions", lambda _snapshot: {"decision/old", "decision/older"})
    assert orphans(snapshot) == {}


def two_with_same_sets(first_sets, second_sets):
    return build(
        decision("one", [{"id": "x", "label": "x", "sets": first_sets}, {"id": "no", "label": "no"}]),
        decision("two", [{"id": "y", "label": "y", "sets": second_sets}, {"id": "no", "label": "no"}]),
    )


def test_pair_with_equal_sets_is_flagged_once_naming_both():
    snapshot = two_with_same_sets(SET, SET)
    assert same_sets_pairs(snapshot) == [("decision/one", "decision/two", "x", "y")]
    findings = [f for f in check(snapshot) if f.check == "C8b"]
    assert [(f.subject, "decision/two" in f.text, f.hint) for f in findings] == [("decision/one", True, True)]


def test_different_values_or_addresses_are_not_a_pair():
    assert same_sets_pairs(two_with_same_sets(SET, {"term/cart": {"says": "Other."}})) == []
    assert same_sets_pairs(two_with_same_sets(SET, {"term/bag": {"says": "A basket of items."}})) == []


def test_options_of_one_decision_do_not_pair_with_each_other():
    snapshot = build(decision("one", [{"id": "x", "label": "x", "sets": SET}, {"id": "y", "label": "y", "sets": SET}]))
    assert check_same_sets(snapshot) == []


def test_put_candidates_share_area_and_address_or_question_words():
    existing = build(
        decision("one", [{"id": "x", "label": "x", "sets": SET}], says="Where does the glossary of every term live?"),
        decision("far", [{"id": "x", "label": "x"}], says="Which colour is the logo?"),
    )
    by_address = decision("new", [{"id": "z", "label": "z", "sets": SET}], says="Totally different.")
    by_words = decision("new", [{"id": "z", "label": "z"}], says="Where does the glossary of each term live?")
    other_area = decision("new", [{"id": "z", "label": "z", "sets": SET}], area="ui", says="Totally different.")
    assert [a for a, _ in similar_decisions(existing, by_address, "decision/new")] == ["decision/one"]
    assert [a for a, _ in similar_decisions(existing, by_words, "decision/new")] == ["decision/one"]
    assert similar_decisions(existing, other_area, "decision/new") == []


def test_put_preview_prints_similar_decisions_for_a_created_decision(tmp_path):
    existing = build(decision("one", [{"id": "x", "label": "x"}, {"id": "no", "label": "no"}], says="Where does the glossary live?"))
    existing.add(Record({"kind": "area", "id": "shop", "area": "shop"}))
    created = {
        "kind": "decision",
        "area": "shop",
        "says": "Where does the glossary live today?",
        "because": ["pain/slip"],
        "options": [{"id": "a", "label": "a"}, {"id": "b", "label": "b"}],
    }
    batch = tmp_path / "batch.json"
    batch.write_text(json.dumps([{"address": "decision/new", "create": created}]))
    out = Out()
    assert preview_command(out, existing, batch) == 0
    assert "similar to decision/new: decision/one" in out.text()
