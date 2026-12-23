"""Check skips the worlds of unpicked options: a citer of what an unpicked option nulls is no hole (ogy-5soj8)."""

from tests.review.test_v3_receipts import persist_snapshot
from tests.v3_records import choose

from ogy.check.checks import check
from ogy.entries.model import Record, Value
from ogy.storage.snapshot import Snapshot, load


def world() -> Snapshot:
    snapshot = Snapshot()
    snapshot.add(Record({"kind": "area", "id": "shop", "area": "shop", "says": "Shop."}))
    snapshot.add(Record({"kind": "flow", "id": "walk", "area": "shop", "says": "The old way."}))
    snapshot.add(Record({"kind": "decision", "id": "cites", "area": "shop", "applies_to": ["flow/walk"]}))
    options: list[Value] = [{"id": "retired", "sets": {"flow/walk": None}}, {"id": "keep"}]
    snapshot.add(Record({"kind": "decision", "id": "way", "area": "shop", "options": options}))
    return snapshot


def dangling(snapshot: Snapshot) -> list[str]:
    return [finding.subject for finding in check(snapshot) if finding.check == "C1"]


def test_unanswered_option_that_nulls_a_cited_entry_leaves_no_hole(tmp_path):
    root = tmp_path / "entries"
    persist_snapshot(root, world())
    assert dangling(load(root)) == []


def test_chosen_option_that_nulls_a_cited_entry_leaves_the_citer_a_hole(tmp_path):
    root = tmp_path / "entries"
    persist_snapshot(root, world())
    choose(root, "retired", decision="decision/way")
    assert dangling(load(root)) == ["decision/cites"]


def test_unchosen_option_of_an_answered_decision_leaves_no_hole(tmp_path):
    root = tmp_path / "entries"
    persist_snapshot(root, world())
    choose(root, "keep", decision="decision/way")
    assert dangling(load(root)) == []
