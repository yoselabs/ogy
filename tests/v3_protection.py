"""Shared history-backed protected-meaning scenarios."""

from copy import deepcopy
from pathlib import Path

from tests.v3_records import load_fixture, record_answer

from ogy.v3.assignments import effective_answers
from ogy.v3.transactions import preview_batch

DECISION = "decision/hold-policy"


def shop():
    snapshot = load_fixture(Path("tests/fixtures/v3/pet-shop"))
    snapshot.entries["parameter/hold"].write("value", 5)
    record_answer(snapshot, DECISION, "long", identity="five")
    return snapshot


def unrelated_edit_preserves_answers(snapshot):
    history = deepcopy(effective_answers(snapshot))
    result = preview_batch(snapshot, [{"address": "parameter/hold", "patch": {"says": "Shop hold duration."}}])
    assert result.snapshot is not None, result.findings
    assert effective_answers(result.snapshot) == history
    assert not any(entry.has("answer") for entry in result.snapshot.entries.values())
    return result.snapshot


def rejected(snapshot, batch, variant):
    before = deepcopy(snapshot)
    result = preview_batch(snapshot, batch)
    assert result.snapshot is None
    assert any(f.variant.value == variant for f in result.findings), result.findings
    assert snapshot == before


def encoded_policy(snapshot, encoding):
    if encoding == "explicit":
        snapshot.answers = effective_answers(snapshot)
