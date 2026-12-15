"""Imported history and inspected batches share one protection verdict in both layouts."""

from typing import cast
lazy from pathlib import Path

import any_yaml
import pytest
from tests.test_v3_answer_creation import FRESH, create_member, creation, resealed, save, shop
from tests.test_v3_history_review import account, seed
from tests.test_v3_mutations import inspected
from tests.test_v3_preview_agrees import inputs
from tests.test_v3_writer import contents
from tests.v3_records import LAYOUTS

from ogy.v3.bases import event_bases
from ogy.v3.fingerprints import fingerprint
from ogy.v3.history import extend_history
from ogy.v3.model import Value, record_data
from ogy.v3.rules import Rule
from ogy.v3.storage import StorageBaseline, read_baseline
from ogy.v3.transactions import preview_batch
lazy from ogy.v3.snapshot import Snapshot


def transition(
    snapshot: Snapshot, option: str, value: Value, *, target: str = "parameter/duration"
) -> tuple[dict[str, Value], dict[str, Value]]:
    event = account(snapshot, chose=option, include_duration=target == "parameter/duration")
    before = record_data(snapshot.entries[target])
    after = {**before, "value": value}
    event["before"] = {**cast("dict[str, Value]", event["before"]), target: fingerprint(before)}
    event["after"] = {**cast("dict[str, Value]", event["after"]), target: fingerprint(after)}
    return event_bases(snapshot, event), {fingerprint(after): after}


def conflicting(root: Path, reverse: bool) -> tuple[StorageBaseline, Value, dict[str, Value], dict[str, Value]]:
    seed(root, options=[{"id": name, "sets": {"parameter/duration": {"value": value}}} for name, value in (("three", 3), ("four", 4))])
    baseline = read_baseline(root)
    first, content = transition(baseline.snapshot, "three", 3)
    second, more = transition(baseline.snapshot, "four", 4)
    second["supersedes"] = [{"event": "first", "target": "decision/policy", "fields": []}]
    pairs = [("first", first), ("second", second)]
    events: dict[str, Value] = dict(reversed(pairs) if reverse else pairs)
    return baseline, {"members": [], "inspection": {}}, events, {**content, **more}


def superseding(root: Path) -> tuple[StorageBaseline, Value, dict[str, Value], dict[str, Value]]:
    baseline = shop(root)
    policy = record_data(read_baseline(root).snapshot.entries["decision/policy"])
    any_yaml.replace(
        root / "decision/policy.yml",
        {**policy, "options": [*cast("list[Value]", policy["options"]), {"id": "nine", "sets": {FRESH: {"value": 9}}}]},
    )
    baseline = read_baseline(root)
    assert save(root, baseline, create_member(), events={"accepted": creation(baseline.snapshot)}).can_save
    baseline = read_baseline(root)
    event, content = transition(baseline.snapshot, "nine", 9, target=FRESH)
    event["supersedes"] = [{"event": "accepted", "target": target, "fields": []} for target in ("decision/policy", FRESH)]
    return baseline, inspected(baseline.snapshot, FRESH, "patch", {"value": 9}), {"second": event}, content


def withdrawal(root: Path) -> tuple[StorageBaseline, Value, dict[str, Value], dict[str, Value]]:
    seed(root, options=[{"id": "keep", "sets": {}}])
    baseline = read_baseline(root)
    old = record_data(baseline.snapshot.entries["parameter/duration"])
    ref = fingerprint(old)
    event: dict[str, Value] = {
        "operation": "remove",
        "at": "2026-12-15T12:00:00+00:00",
        "where": "unknown",
        "by": "owner",
        "before": {"parameter/duration": ref},
        "after": {"parameter/duration": None},
        "reason": "Retire duration.",
    }
    batch = inspected(baseline.snapshot, "parameter/duration", "withdraw", {"reason": "Retire duration."})
    return baseline, batch, {"removed": event}, {ref: old}


def unrelated(root: Path) -> tuple[StorageBaseline, Value, dict[str, Value], dict[str, Value]]:
    seed(root, options=[{"id": "five", "sets": {"parameter/hold": {"value": 5}}}])
    any_yaml.replace(root / "parameter/hold.yml", {"kind": "parameter", "id": "hold", "area": "work", "value": 3})
    baseline = read_baseline(root)
    event, content = transition(baseline.snapshot, "five", 5, target="parameter/hold")
    batch = inspected(baseline.snapshot, "parameter/hold", "patch", {"value": 5})
    accepted = save(root, baseline, batch, events={"accepted": event}, content=content)
    assert accepted.can_save, accepted.findings
    baseline = read_baseline(root)
    ref = fingerprint(record_data(baseline.snapshot.entries["area/work"]))
    unrelated_event: dict[str, Value] = {
        "operation": "put",
        "at": "2026-12-15T12:00:00+00:00",
        "where": "unknown",
        "by": "agent",
        "before": {"area/work": ref},
        "after": {"area/work": ref},
    }
    return baseline, inspected(baseline.snapshot, "parameter/hold", "patch", {"value": 7}), {"unrelated": unrelated_event}, {}


@LAYOUTS
@pytest.mark.parametrize(
    "case, expected, message",
    [
        ("conflict", Rule.PROTECTED_MEANING, "direct replacement of approved meaning"),
        ("conflict-reversed", Rule.PROTECTED_MEANING, "direct replacement of approved meaning"),
        ("superseding", Rule.PROTECTED_MEANING, "direct replacement of approved meaning"),
        ("withdrawal", Rule.BATCH_SHAPE, "identity duration is already used or reserved"),
        ("unrelated", Rule.PROTECTED_MEANING, "direct replacement of approved meaning"),
        ("retired", Rule.BATCH_SHAPE, "history resurrects retired identity"),
        ("fork", Rule.BATCH_SHAPE, "history conflict: fork"),
        ("stale", Rule.DISPLAYED_BINDING, "displayed binding is missing or stale"),
        ("updated", None, ""),
        ("second", Rule.SUBJECT_ID, "area cannot be written through sets"),
        ("value", Rule.PROTECTED_MEANING, "direct replacement of approved meaning"),
        ("valid", None, ""),
    ],
)
def test_import_protection_agrees(tmp_path, layout, case, expected, message):
    root = tmp_path / layout
    if case.startswith("conflict"):
        baseline, batch, events, content = conflicting(root, case.endswith("reversed"))
    elif case == "superseding":
        baseline, batch, events, content = superseding(root)
    elif case == "withdrawal":
        baseline, batch, events, content = withdrawal(root)
    elif case == "unrelated":
        baseline, batch, events, content = unrelated(root)
    else:
        baseline, batch, events, content = inputs(root, case)
    history = extend_history(baseline.snapshot.history, resealed(events), content)
    before = contents(root)
    preview = preview_batch(baseline.snapshot, batch, preview_only=False, creation_history=history)
    saved = save(root, baseline, batch, events=events, content=content)
    assert preview.can_save == saved.can_save, (preview.findings, saved.findings)
    assert sorted((f.variant, f.text) for f in preview.findings) == sorted((f.variant, f.text) for f in saved.findings)
    assert saved.can_save is (expected is None), saved.findings
    if expected is not None:
        assert any(f.variant == expected and message in f.text for f in saved.findings), saved.findings
        assert contents(root) == before
