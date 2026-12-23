"""An answered option that nulls an entity is not refused because the unchosen options still patch it (ogy-f2kz4)."""

from tests.review.test_v3_receipts import persist_snapshot
from tests.v3_records import choose

from ogy.entries.model import Record, Value
from ogy.storage.snapshot import Snapshot, load

FLOW = "flow/walk"


def world() -> Snapshot:
    snapshot = Snapshot()
    snapshot.add(Record({"kind": "area", "id": "shop", "area": "shop", "says": "Shop."}))
    snapshot.add(Record({"kind": "flow", "id": "walk", "area": "shop", "says": "The old way."}))
    options: list[Value] = [
        {"id": "reworded", "sets": {FLOW: {"says": "A new way."}}},
        {"id": "retired", "sets": {FLOW: None}},
        {"id": "omit"},
    ]
    snapshot.add(Record({"kind": "decision", "id": "way", "area": "shop", "options": options}))
    return snapshot


def test_answering_the_option_that_nulls_an_entity_is_not_blocked_by_an_unchosen_patch(tmp_path):
    root = tmp_path / "entries"
    persist_snapshot(root, world())
    result = choose(root, "retired", decision="decision/way")
    assert result.can_save, result.findings
    assert FLOW not in load(root).entries
