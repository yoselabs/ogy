"""Durable global and qualified reservations, independent of placement (ogy-112p)."""

from copy import deepcopy

import any_yaml
import pytest
from tests.test_v3_mutations import inspected, seed
from tests.test_v3_writer import contents
from tests.v3_history import retain_loss

from ogy.v3.cli import run
from ogy.v3.snapshot import load
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch
lazy from ogy.v3.model import Value

PARTS = [
    ("term", {"facts": {"old": {"says": "Old."}}}, {"facts": {"old": None}}, {("term/draft#facts", "old")}),
    ("term", {"states": {"old": {"says": "Old."}}}, {"states": {"old": None}}, {("term/draft#states", "old")}),
    ("decision", {"options": [{"id": "old", "label": "Old."}]}, {"options": []}, {("decision/draft#options", "old")}),
    ("flow", {"entries": [{"id": "old", "kind": "start"}]}, {"entries": []}, {("flow/draft#entries", "old")}),
    (
        "flow",
        {"steps": [{"id": "old", "outcomes": [{"id": "done"}]}]},
        {"steps": []},
        {("flow/draft#steps", "old"), ("flow/draft#steps/old/outcomes", "done")},
    ),
    (
        "flow",
        {"steps": [{"id": "old", "outcomes": [{"id": "done"}]}]},
        {"steps": [{"id": "old", "outcomes": []}]},
        {("flow/draft#steps/old/outcomes", "done")},
    ),
]


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("kind,fields,patch,expected", PARTS)
def test_every_qualified_identity_is_reserved_after_loss_and_cannot_return_after_a_move(tmp_path, *, layout, kind, fields, patch, expected):
    root = tmp_path / layout
    seed(root)
    address = f"{kind}/draft"
    original: dict[str, Value] = {"kind": kind, "id": "draft", "area": "work", **deepcopy(fields)}
    any_yaml.replace(root / f"{address}.yml", original)
    baseline = read_baseline(root)
    result = save_batch(root, baseline, inspected(baseline.snapshot, address, "patch", patch, reason="Retired part."))
    assert result.can_save
    loaded = load(root)
    assert loaded.reserved_parts == expected
    moved = save_batch(root, read_baseline(root), inspected(loaded, address, "move", {"area": "shop"}))
    assert moved.can_save
    loaded = load(root)
    original["area"] = "shop"
    before = contents(root)
    assert not save_batch(root, read_baseline(root), inspected(loaded, address, "patch", original)).can_save
    assert contents(root) == before
    # A local id is scoped to its permanent parent, not its former area.
    separate: Value = {
        "members": [{"address": f"{kind}/separate", "create": {"area": "shop", **deepcopy(fields)}}],
        "inspection": {"absent": [f"{kind}/separate"]},
    }
    assert save_batch(root, read_baseline(root), separate).can_save


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_reader_reports_reintroduced_qualified_identity_as_integrity(tmp_path, layout):
    root = tmp_path / layout
    seed(root)
    before = {"kind": "flow", "id": "draft", "area": "work", "steps": [{"id": "old"}]}
    retain_loss(root, "retired", before, {"kind": "flow", "id": "draft", "area": "work"})
    any_yaml.replace(root / "flow/draft.yml", {**before, "area": "shop"})
    snapshot = load(root)
    assert not snapshot.errors
    assert run(["check", str(root)]) == 3


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_conversion_retains_displaced_draft_and_requires_reason(tmp_path, layout):
    root = tmp_path / layout
    seed(root)
    baseline = read_baseline(root)
    original = contents(root)
    assert not save_batch(root, baseline, inspected(baseline.snapshot, "parameter/duration", "convert", {"value": 3})).can_save
    assert contents(root) == original
    result = save_batch(
        root, baseline, inspected(baseline.snapshot, "parameter/duration", "convert", {"value": 3}, reason="Convert draft units.")
    )
    assert result.can_save
    loaded = load(root)
    event = next(iter(loaded.history.events.values()))
    assert event.text("operation") == "convert"
    ref = event.child("before").text("parameter/duration")
    assert loaded.history.resolve("parameter/duration", ref, loaded.entries)["value"] == 5
    assert loaded.entries["parameter/duration"].value("value") == 3


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_conversion_supersedes_only_changed_fields_and_preserves_approved_value(tmp_path, layout):
    root = tmp_path / layout
    seed(root)
    baseline = read_baseline(root)
    assert save_batch(
        root, baseline, inspected(baseline.snapshot, "parameter/duration", "convert", {"value": 4}, reason="Draft conversion.")
    ).can_save
    any_yaml.replace(
        root / "decision/policy.yml",
        {
            "kind": "decision",
            "id": "policy",
            "area": "work",
            "options": [{"id": "four", "sets": {"parameter/duration": {"value": 4}}}],
            "answer": {"chose": "four"},
        },
    )
    baseline = read_baseline(root)
    first = set(baseline.snapshot.history.events)
    result = save_batch(
        root, baseline, inspected(baseline.snapshot, "parameter/duration", "convert", {"unit": "days"}, reason="Add draft units.")
    )
    assert result.can_save
    loaded = load(root)
    event = loaded.history.events[next(iter(loaded.history.events.keys() - first))]
    assert [item.value("fields") for item in event.records("supersedes")] == [[["unit"]]]
    assert loaded.entries["parameter/duration"].value("value") == 4
