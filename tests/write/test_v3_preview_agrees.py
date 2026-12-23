"""Save-bound previews and publication give the same creation-import verdict."""

from dataclasses import replace
from typing import cast

import pytest
from tests.review.test_v3_history_review import account
from tests.write.test_v3_answer_creation import CREATED, FRESH, create_member, creation, resealed, save, saved_creation, shop
from tests.write.test_v3_mutations import inspected

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Value, record_data
from ogy.events.bases import event_bases
from ogy.events.history import extend_history
from ogy.review.inspections import binding_value
from ogy.storage.storage import read_baseline
from ogy.write.transactions import preview_batch


def inputs(root, case):
    if case == "second":
        saved_creation(root)
        baseline = read_baseline(root)
    else:
        baseline = shop(root)
    snapshot = baseline.snapshot
    batch = create_member()
    events: dict[str, Value] = {"accepted": creation(snapshot)}
    recorded = {"kind": "parameter", "id": "fresh", **CREATED}
    content: dict[str, Value] = {fingerprint(recorded): recorded}
    if case == "retired":
        old: dict[str, Value] = {"kind": "term", "id": "fresh", "area": "work", "says": "Old meaning."}
        ref = fingerprint(old)
        content[ref] = old
        events["retired"] = {
            "operation": "remove",
            "at": "2026-12-14T11:00:00+00:00",
            "where": "unknown",
            "by": "owner",
            "before": {"term/fresh": ref},
            "after": {"term/fresh": None},
            "reason": "Retire the old meaning.",
        }
    elif case == "fork":
        waiting = account(snapshot, chose="choose", pending=True, include_duration=False)
        waiting["before"] = {**cast("dict[str, Value]", waiting["before"]), FRESH: None}
        waiting["after"] = dict(waiting["before"])
        events["waiting"] = waiting
    elif case in {"stale", "updated"}:
        view = snapshot
        if case == "updated":
            view = replace(snapshot, history=extend_history(snapshot.history, resealed(events), content).reviewed(snapshot.entries))
        assert isinstance(batch, dict) and isinstance(batch["inspection"], dict)
        batch["inspection"]["bindings"] = [{"address": "decision/policy", "seen": fingerprint(binding_value(view, "decision/policy"))}]
    elif case == "value":
        batch = create_member({**CREATED, "value": 9})
    elif case == "second":
        event = account(baseline.snapshot, chose="choose", include_duration=False)
        before = record_data(baseline.snapshot.entries[FRESH])
        after = {**before, "says": "An added description."}
        event["before"] = {**cast("dict[str, Value]", event["before"]), FRESH: fingerprint(before)}
        event["after"] = {**cast("dict[str, Value]", event["after"]), FRESH: fingerprint(after)}
        events = {"second": event_bases(snapshot, event)}
        content = {fingerprint(after): after}
        batch = inspected(baseline.snapshot, FRESH, "patch", {"says": after["says"]})
    return baseline, batch, events, content


@pytest.mark.parametrize(
    "case, message",
    [
        ("retired", "history resurrects retired identity"),
        ("fork", "history conflict: fork for decision/policy"),
        ("stale", "displayed binding is missing or stale; show it again"),
        ("updated", ""),
    ],
)
def test_imported_history_and_bindings_have_writer_verdict(tmp_path, case, message):
    root = tmp_path / "entries"
    baseline, batch, events, content = inputs(root, case)
    history = extend_history(baseline.snapshot.history, resealed(events), content)
    preview = preview_batch(baseline.snapshot, batch, preview_only=False, creation_history=history)
    saved = save(root, baseline, batch, events=events, content=content)
    assert saved.can_save == (not message), saved.findings
    assert preview.can_save == saved.can_save, preview.findings
    assert sorted(f.text for f in preview.findings) == sorted(f.text for f in saved.findings)
    if message:
        assert any(message in f.text for f in preview.findings), preview.findings


@pytest.mark.parametrize("case", ["retired", "fork", "stale", "updated", "second", "value", "valid"])
def test_save_bound_preview_agrees_for_all_creation_inputs(tmp_path, case):
    root = tmp_path / "entries"
    baseline, batch, events, content = inputs(root, case)
    history = extend_history(baseline.snapshot.history, resealed(events), content)
    preview = preview_batch(baseline.snapshot, batch, preview_only=False, creation_history=history)
    saved = save(root, baseline, batch, events=events, content=content)
    assert preview.can_save == saved.can_save, (preview.findings, saved.findings)
    assert sorted(f.text for f in preview.findings) == sorted(f.text for f in saved.findings)
