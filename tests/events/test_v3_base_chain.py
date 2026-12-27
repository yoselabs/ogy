"""Stored independent bases and target-local event chains (ogy-lmh64)."""

import any_yaml
import pytest
from tests.publication_process import PublicationZygote
from tests.review.test_v3_receipts import shop
from tests.v3_records import choose, files
from tests.write.test_v3_mutations import inspected
from tests.write.test_v3_publication import copy_base, publication_fixture
from tests.write.test_v3_switches_chain import patch, seed
from tests.write.test_v3_switches_oracle import TARGET, ask, seeded

from ogy.entries.model import Record, Value, record_data, same_literal
from ogy.entries.values import Unresolved
from ogy.events.history_chain import head
from ogy.events.history_events import read_event, seal_answer
from ogy.storage.snapshot import load
from ogy.storage.storage import read_baseline
from ogy.write import writer
from ogy.write.publication import candidate_meaning
from ogy.write.writer import save_batch


def stored(root, target: str = TARGET) -> tuple[str, Value]:
    current = head(load(root).history.ledger({}), target)
    assert current is not None
    (key,), base = current
    return key, base


def test_put_over_prescribed_leaf_is_refused_and_noop_writes_no_event(tmp_path):
    root = tmp_path / "entries"
    seed(root, shop())
    assert choose(root, "three").can_save
    baseline = read_baseline(root)
    before = files(root)
    rejected = save_batch(root, baseline, inspected(baseline.snapshot, "parameter/hold", "patch", {"value": 7}))
    assert not rejected.can_save
    assert any("direct replacement of approved meaning" in finding.text for finding in rejected.findings)
    assert files(root) == before
    patch(root, "parameter/hold", {"value": 3})
    assert files(root) == before


def test_two_successors_of_one_target_head_are_recorded_on_load(tmp_path):
    root = tmp_path / "entries"
    seed(root, shop())
    assert choose(root, "three").can_save
    patch(root, "parameter/hold", {"says": "Independent."})
    loaded = load(root)
    key, _ = stored(root, "parameter/hold")
    event = loaded.history.events[key]
    assert event.text("operation") == "put"
    any_yaml.replace(root / "history/events/fork.yml", record_data(event))
    assert "parameter/hold" in load(root).forks
    assert not load(root).errors


def test_contradictory_instants_on_unrelated_chain_do_not_block_switch(tmp_path):
    root = tmp_path / "entries"
    snapshot = shop()
    snapshot.add(Record({"kind": "term", "id": "side", "area": "shop", "says": "Original."}))
    snapshot.add(
        Record(
            {"kind": "decision", "id": "side-policy", "area": "shop", "options": [{"id": "set", "sets": {"term/side": {"says": "Set."}}}]}
        )
    )
    seed(root, snapshot)
    assert choose(root, "set", decision="decision/side-policy").can_save
    patch(root, "term/side", {"avoid": ["Elsewhere"]})
    loaded = load(root)
    key, _ = stored(root, "term/side")
    data = record_data(loaded.history.events[key])
    data["at"] = "2000-01-01T00:00:00+00:00"
    any_yaml.replace(root / f"history/events/{key}.yml", data)
    assert not load(root).errors
    for option in ("three", "five"):
        result = choose(root, option)
        assert result.can_save, result.findings
    assert load(root).entries["term/side"].value("avoid") == ["Elsewhere"]


@pytest.mark.parametrize("choice", ["switch", "withdraw", "new-answer"])
def test_legacy_answered_target_refuses_without_inventing_a_base(tmp_path, choice):
    root = tmp_path / "entries"
    snapshot = shop()
    snapshot.entries["decision/policy"].write(
        "options",
        [
            {"id": "three", "sets": {"parameter/hold": {"value": 3}}},
            {"id": "five", "sets": {"parameter/hold": {"value": 5}}},
            {"id": "omit"},
        ],
    )
    snapshot.add(
        Record(
            {"kind": "decision", "id": "other", "area": "shop", "options": [{"id": "set", "sets": {"parameter/hold": {"says": "Other."}}}]}
        )
    )
    seed(root, snapshot)
    assert choose(root, "three").can_save
    loaded = load(root)
    key, event = next(iter(loaded.history.events.items()))
    data = record_data(event)
    data.pop("base")
    data.pop("follows", None)
    any_yaml.replace(root / f"history/events/{key}.yml", seal_answer(key, data))
    assert not load(root).errors
    before = files(root)
    result = (
        choose(root, "set", decision="decision/other") if choice == "new-answer" else choose(root, "five" if choice == "switch" else "omit")
    )
    assert not result.can_save
    assert any(
        "answered target parameter/hold has no stored independent base; it predates base tracking" in finding.text
        for finding in result.findings
    )
    assert files(root) == before


def test_null_empty_and_partial_bases_roundtrip_without_becoming_entries(tmp_path):
    root = tmp_path / "entries"
    seeded(root, None, {"apply": {"area": "shop", "says": "Chosen."}})
    assert choose(root, "apply").can_save
    assert stored(root)[1] is None
    patch(root, TARGET, {"facts": {}})
    assert same_literal(stored(root)[1], {"facts": {}})
    patch(root, TARGET, {"facts": None})
    assert same_literal(stored(root)[1], {})
    result = choose(root, "omit")
    assert result.can_save, result.findings
    assert TARGET in load(root).entries


@pytest.mark.parametrize("literal", [False, 0, 0.0, -0.0, "0", True, 1])
def test_typed_base_values_roundtrip_exactly(tmp_path, literal):
    root = tmp_path / "entries"
    snapshot = shop()
    snapshot.entries["parameter/hold"].write("value", literal)
    snapshot.entries["decision/policy"].write("options", [{"id": "set", "sets": {"parameter/hold": {"unit": "weeks"}}}, {"id": "omit"}])
    seed(root, snapshot)
    result = choose(root, "set")
    assert result.can_save, result.findings
    _, base = stored(root, "parameter/hold")
    assert isinstance(base, dict)
    assert same_literal(base["value"], literal)
    assert choose(root, "omit").can_save
    assert same_literal(load(root).entries["parameter/hold"].value("value"), literal)


def test_restored_base_decodes_unresolved_entry_fields(tmp_path):
    root = tmp_path / "entries"
    snapshot = shop()
    snapshot.entries["parameter/hold"].write("value", Unresolved.UNKNOWN)
    snapshot.entries["decision/policy"].write("options", [{"id": "set", "sets": {"parameter/hold": {"value": 3}}}, {"id": "omit"}])
    seed(root, snapshot)
    assert choose(root, "set").can_save
    assert choose(root, "omit").can_save
    assert load(root).entries["parameter/hold"].value("value") is Unresolved.UNKNOWN


@pytest.mark.parametrize("operation", ["root", "put", "switch"])
def test_forged_base_is_refused_even_when_answer_is_resealed(tmp_path, operation):
    root = tmp_path / "entries"
    seed(root, shop())
    assert choose(root, "three").can_save
    if operation == "put":
        patch(root, "parameter/hold", {"says": "Independent."})
    elif operation == "switch":
        assert choose(root, "five").can_save
    key, _ = stored(root, "parameter/hold")
    data = record_data(load(root).history.events[key])
    bases = data["base"]
    assert isinstance(bases, dict)
    bases["parameter/hold"] = {"says": "Forged independent content."}
    if data["operation"] == "answer":
        data = seal_answer(key, data)
    any_yaml.replace(root / f"history/events/{key}.yml", data)
    assert any("stored independent base differs from event change: parameter/hold" in error.text for error in load(root).errors)


def test_pending_omit_follows_head_without_changing_base(tmp_path):
    root = tmp_path / "entries"
    seeded(root, {}, {"apply": {"says": "Chosen."}})
    assert choose(root, "apply").can_save
    patch(root, TARGET, {"facts": {}})
    previous, base = stored(root)
    result = ask(root, "omit", pending=True)
    assert result.can_save, result.findings
    loaded = load(root)
    current, value = stored(root)
    # The observation hangs off the head instead of becoming it, so a concurrent edit of the head does not fork.
    assert current == previous and same_literal(value, base)
    (event,) = (e for e in loaded.history.events.values() if e.text("condition") == "pending")
    follows = event.value("follows")
    assert isinstance(follows, list) and {"event": previous, "target": TARGET} in follows


def test_failed_publication_rolls_back_based_put_and_its_content(tmp_path, monkeypatch):
    root = tmp_path / "entries"
    seed(root, shop())
    assert choose(root, "three").can_save
    baseline = read_baseline(root)
    before = files(tmp_path)

    def fail(*args, **kwargs):
        message = "injected publication verification failure"
        raise ValueError(message)

    monkeypatch.setattr(writer, "reload_candidate", fail)
    result = save_batch(root, baseline, inspected(baseline.snapshot, "parameter/hold", "patch", {"says": "Independent."}))
    assert not result.can_save
    assert files(tmp_path) == before
    assert not load(root).errors


def test_interrupted_base_publication_recovers_events_and_content_together(tmp_path):
    template = tmp_path / "template" / "entries"
    baseline, events, content = publication_fixture(template)
    original = candidate_meaning(baseline.snapshot)
    control = tmp_path / "control" / "entries"
    copy_base(template, control)
    with PublicationZygote().running() as helper:
        status, trace = helper.run_interruption(control, events, content)
        assert status == 0
        completed = load(control)
        assert not completed.errors
        expected = candidate_meaning(completed)
        assert head(completed.history.ledger({}), "parameter/duration") is not None
        assert head(completed.history.ledger({}), "term/new") is not None
        boundaries = [index for index, (kind, path) in enumerate(trace, 1) if kind == "link" and "/history/" in path]
        assert boundaries
        for stop in boundaries:
            root = tmp_path / f"interrupted-{stop}" / "entries"
            copy_base(template, root)
            status, _ = helper.run_interruption(root, events, content, stop)
            assert status == 73
            recovered = load(root)
            assert not recovered.errors
            assert any(same_literal(candidate_meaning(recovered), value) for value in (original, expected))


@pytest.mark.parametrize(
    "bad", [{"base": []}, {"base": {"term/outside": {}}}, {"base": {TARGET: 0}}, {"follows": [{"event": "root", "target": TARGET}]}]
)
def test_event_codec_refuses_malformed_base_members(bad):
    ref = "a" * 64
    data: dict[str, Value] = {
        "operation": "put",
        "at": "2026-12-15T00:00:00+00:00",
        "where": "unknown",
        "by": "agent",
        "before": {TARGET: ref},
        "after": {TARGET: ref},
        **bad,
    }
    with pytest.raises(ValueError):
        read_event("invalid", data)
