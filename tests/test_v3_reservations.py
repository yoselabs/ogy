"""Durable global and qualified reservations, independent of placement (ogy-112p)."""

import sys
from copy import deepcopy
from dataclasses import replace
lazy from collections.abc import Callable
lazy from types import FrameType

import any_yaml
import pytest
from tests.test_v3_history import event as account
from tests.test_v3_history import policy_content
from tests.test_v3_mutations import inspected, seed
from tests.test_v3_writer import contents
from tests.v3_history import retain_loss
from tests.v3_records import write_answer

from ogy.v3 import history as history_module
from ogy.v3 import snapshot as snapshot_module
from ogy.v3.checks import check
from ogy.v3.cli import run
from ogy.v3.inspections import fingerprint
from ogy.v3.model import Record
from ogy.v3.snapshot import Snapshot, base_path, load
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch
lazy from ogy.v3.model import Value

type Trace = Callable[[FrameType, str, object], Trace | None]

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
@pytest.mark.parametrize("revision", [".", "saved"])
@pytest.mark.parametrize(
    "operation,side", [("remove", "before"), ("convert", "before"), ("convert", "after"), ("put", "before"), ("put", "after")]
)
@pytest.mark.parametrize(
    "left,right,collides",
    [
        ("term/former", "pain/former", True),
        ("term/former", "term/FORMER", True),
        ("term/K", "pain/\u212a", True),
        ("term/former", "pain/different", False),
    ],
)
def test_each_historical_image_has_the_same_global_identity_rule_as_live_check(
    tmp_path, monkeypatch, capsys, *, layout, revision, operation, side, left, right, collides
):
    root = tmp_path / layout
    seed(root)
    bodies: dict[str, dict[str, Value]] = {
        address: {"kind": address.partition("/")[0], "id": address.partition("/")[2], "area": "work", "says": "Archived."}
        for address in (left, right)
    }
    live = Snapshot(entries={address: Record(body) for address, body in bodies.items()})
    assert any(f.check == "R1" for f in check(live)) is collides
    refs: dict[str, Value] = {address: fingerprint(body) for address, body in bodies.items()}
    absent: dict[str, Value] = dict.fromkeys(bodies)
    before = refs if side == "before" else absent
    after = refs if side == "after" or operation == "put" else absent
    event = account(operation, before, after, identity="image")
    content: dict[str, Value] = {fingerprint(body): body for body in bodies.values()}
    original = contents(root)
    result = save_batch(root, read_baseline(root), {"members": [], "inspection": {}}, events={"image": event}, content=content)
    imported = contents(root)
    for key, body in content.items():
        any_yaml.replace(root / f"history/content/{key}.yml", body)
    any_yaml.replace(root / "history/events/image.yml", event)
    frozen = {path: path.read_bytes() for path in root.rglob("*.yml")}
    base = base_path(root)
    frozen[base] = base.read_bytes()

    def immutable_files(_root, _base, _revision, snapshot):
        snapshot.context = replace(snapshot.context, revision="b" * 40)
        return frozen.copy()

    monkeypatch.setattr(snapshot_module, "revision_files", immutable_files)
    status = run(["check", str(root), "--rev", revision])
    output = capsys.readouterr().out
    assert (result.can_save, status) == (not collides, 3 if collides else 0)
    if collides:
        assert any("identity" in f.text and "already used" in f.text for f in result.findings)
        assert imported == original
        assert "identity" in output and "already used" in output
    if revision != ".":
        assert "b" * 40 in output


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("qualified", [False, True])
@pytest.mark.parametrize("operation", ["remove", "convert"])
@pytest.mark.parametrize("reverse", [False, True])
def test_later_effective_before_image_cannot_consume_a_retired_identity(tmp_path, *, layout, qualified, operation, reverse):
    root = tmp_path / layout
    seed(root)
    address = "term/former"
    first: dict[str, Value] = {"kind": "term", "id": "former", "area": "work", "facts": {"old": {"says": "A."}}}
    second: dict[str, Value] = {**first, "says": "Unrecorded changed draft B."}
    after: dict[str, Value] | None = {"kind": "term", "id": "former", "area": "work"} if qualified else None
    if after:
        any_yaml.replace(root / f"{address}.yml", after)
    last = fingerprint(after) if after else None
    records: dict[str, Value] = {
        "retired": account("remove", {address: fingerprint(first)}, {address: last}),
        "again": account(
            operation, {address: fingerprint(second)}, {address: last}, supersedes=[{"event": "retired", "target": address, "fields": []}]
        ),
    }
    if reverse:
        records = dict(reversed(records.items()))
    content: dict[str, Value] = {fingerprint(first): first, fingerprint(second): second}
    original = contents(root)
    result = save_batch(root, read_baseline(root), {"members": [], "inspection": {}}, events=records, content=content)
    assert not result.can_save and any("retired" in f.text for f in result.findings)
    assert contents(root) == original
    for key, body in records.items():
        any_yaml.replace(root / f"history/events/{key}.yml", body)
    for key, body in content.items():
        any_yaml.replace(root / f"history/content/{key}.yml", body)
    assert run(["check", str(root)]) == 3


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("qualified", [False, True])
def test_cli_cannot_hide_reintroduced_content_by_retiring_it_again(tmp_path, capsys, layout, qualified):
    root = tmp_path / layout
    seed(root)
    address = "term/former"
    old: dict[str, Value] = {"kind": "term", "id": "former", "area": "work", "facts": {"old": {"says": "A."}}}
    any_yaml.replace(root / f"{address}.yml", old)
    baseline = read_baseline(root)
    operation = "patch" if qualified else "withdraw"
    fields: Value = {"facts": {"old": None}} if qualified else {"reason": "Retire it."}
    batch = inspected(baseline.snapshot, address, operation, fields)
    assert save_batch(root, baseline, batch).can_save
    if qualified:
        baseline = read_baseline(root)
        assert save_batch(root, baseline, inspected(baseline.snapshot, address, "move", {"area": "shop"})).can_save
    any_yaml.replace(root / f"{address}.yml", {**old, "area": "shop", "says": "Reintroduced B."})
    assert run(["check", str(root)]) == 3
    baseline = read_baseline(root)
    file = tmp_path / "batch.yml"
    any_yaml.replace(file, inspected(baseline.snapshot, address, operation, fields))
    original = contents(root)
    assert run(["put", str(root), "--file", str(file), "--preview"]) == 3
    assert run(["put", str(root), "--file", str(file)]) == 3
    assert contents(root) == original


def test_independent_history_validation_scales_with_material_not_event_pairs():
    """Count executed validator lines, avoiding clock thresholds or private loop structure."""

    def measure(size: int) -> int:
        events: dict[str, Value] = {}
        content: dict[str, Value] = {}
        for i in range(size):
            address = f"term/item-{i}"
            before: dict[str, Value] = {"kind": "term", "id": f"item-{i}", "area": "work", "says": "Before."}
            after: dict[str, Value] = {**before, "says": "After."}
            events[f"event-{i}"] = account("put", {address: fingerprint(before)}, {address: fingerprint(after)})
            content.update({fingerprint(before): before, fingerprint(after): after})
        history = history_module.extend_history(history_module.History(), events, content)
        count = 0

        def trace(frame: FrameType, event: str, _arg: object) -> Trace | None:
            nonlocal count
            if frame.f_code.co_filename != history_module.__file__:
                return None
            if event == "line":
                count += 1
            return trace

        previous = sys.gettrace()
        try:
            sys.settrace(trace)
            history_module.validate_history(history, {})
        finally:
            sys.settrace(previous)
        return count

    small, medium, large = (measure(n) for n in (40, 160, 640))
    assert medium < 6 * small and large < 6 * medium, (small, medium, large)


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("qualified", [False, True])
def test_import_cannot_resurrect_a_retired_identity_then_remove_it_again(tmp_path, layout, qualified):
    root = tmp_path / layout
    seed(root)
    address = "term/draft"
    old: dict[str, Value] = {"kind": "term", "id": "draft", "area": "work", "facts": {"old": {"says": "Old."}}}
    after: dict[str, Value] | None = {"kind": "term", "id": "draft", "area": "work"} if qualified else None
    retain_loss(root, "retired", old, after)
    if after:
        any_yaml.replace(root / f"{address}.yml", after)
    baseline = read_baseline(root)
    assert not baseline.snapshot.errors
    first, last = fingerprint(old), fingerprint(after) if after else None
    common: dict[str, Value] = {"at": "2026-12-14T12:00:00+00:00", "where": "unknown", "by": "agent"}
    imported: dict[str, Value] = {
        "restore": {
            **common,
            "operation": "put",
            "before": {address: last},
            "after": {address: first},
            "supersedes": [{"event": "retired", "target": address, "fields": []}],
        },
        "again": {
            **common,
            "operation": "remove",
            "reason": "Retired again.",
            "before": {address: first},
            "after": {address: last},
            "supersedes": [{"event": "restore", "target": address, "fields": []}],
        },
    }
    original = contents(root)
    result = save_batch(root, baseline, {"members": [], "inspection": {}}, events=imported)
    assert not result.can_save and any("retired" in f.text for f in result.findings)
    assert contents(root) == original


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("qualified", [False, True])
def test_pending_accounts_can_reference_retired_content_without_restoring_it(tmp_path, layout, qualified):
    root = tmp_path / layout
    seed(root)
    address = "term/draft"
    old: dict[str, Value] = {"kind": "term", "id": "draft", "area": "work", "facts": {"old": {"says": "Old."}}}
    after: dict[str, Value] | None = {"kind": "term", "id": "draft", "area": "work"} if qualified else None
    retain_loss(root, "retired", old, after)
    if after:
        any_yaml.replace(root / f"{address}.yml", after)
    pending = account(
        "answer",
        {address: fingerprint(after) if after else None},
        {address: fingerprint(old)},
        condition="pending",
        supersedes=[{"event": "retired", "target": address, "fields": []}],
    )
    result = save_batch(root, read_baseline(root), {"members": [], "inspection": {}}, events={"pending": pending}, content=policy_content())
    assert result.can_save
    loaded = load(root)
    assert not loaded.errors
    assert loaded.history.events["pending"].text("condition") == "pending"
    assert ("draft" in loaded.reserved_ids) is not qualified
    assert ("term/draft#facts", "old") in loaded.reserved_parts


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("operation", ["put", "remove"])
def test_phase_four_qualified_loss_evidence_requires_an_explicit_loss_operation(tmp_path, layout, operation):
    """Slice 17 put-loss inputs need conversion; correctly authored loss records retain all evidence."""
    root = tmp_path / layout
    seed(root)
    old: dict[str, Value] = {"kind": "term", "id": "draft", "area": "work", "facts": {"old": {"says": "Old."}}}
    after: dict[str, Value] = {"kind": "term", "id": "draft", "area": "work"}
    any_yaml.replace(root / "term/draft.yml", after)
    data = account(operation, {"term/draft": fingerprint(old)}, {"term/draft": fingerprint(after)})
    original = contents(root)
    result = save_batch(
        root, read_baseline(root), {"members": [], "inspection": {}}, events={"loss": data}, content={fingerprint(old): old}
    )
    assert result.can_save is (operation == "remove")
    if operation == "put":
        assert contents(root) == original
        assert any("put cannot disguise" in f.text for f in result.findings)
    else:
        loaded = load(root)
        assert loaded.history.resolve("term/draft", fingerprint(old), loaded.entries) == old
        assert ("term/draft#facts", "old") in loaded.reserved_parts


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
        {"kind": "decision", "id": "policy", "area": "work", "options": [{"id": "four", "sets": {"parameter/duration": {"value": 4}}}]},
    )
    write_answer((root / "decision/policy.yml").parent.parent, "decision/policy", "four", synthetic=True)
    baseline = read_baseline(root)
    first = set(baseline.snapshot.history.events)
    result = save_batch(
        root, baseline, inspected(baseline.snapshot, "parameter/duration", "convert", {"unit": "days"}, reason="Add draft units.")
    )
    assert result.can_save
    loaded = load(root)
    event = loaded.history.events[next(iter(loaded.history.events.keys() - first))]
    superseded = event.records("supersedes")
    assert {item.text("event") for item in superseded} == first
    assert all(item.text("target") == "parameter/duration" and item.value("fields") == [["unit"]] for item in superseded)
    assert loaded.entries["parameter/duration"].value("value") == 4
