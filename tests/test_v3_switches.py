"""Reviewed changes of effective answers through the one answer transaction (ogy-qma3)."""

from dataclasses import replace
from pathlib import Path
from shutil import copytree

import pytest
from tests.test_v3_answer_creation import CREATED, FRESH, resealed, saved_creation
from tests.test_v3_answers import files
from tests.test_v3_mutations import inspected
from tests.test_v3_receipts import granted_shop, persist_snapshot, shop
from tests.test_v3_review_cards import delegate
from tests.v3_records import record_answer

from ogy.v3 import answers
from ogy.v3.answers import answer_batch
from ogy.v3.assignments import effective_answers
from ogy.v3.cli import run
from ogy.v3.fingerprints import fingerprint
from ogy.v3.history import History
from ogy.v3.history_events import answer_binding
from ogy.v3.model import Record, Value, record_data
from ogy.v3.review_cards import review_cards
from ogy.v3.snapshot import load
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch

LAYOUTS = pytest.mark.parametrize("layout", ["entries", "facts"])


def edit(root, address, field, value, *, corrupt=False):
    if not corrupt:
        baseline = read_baseline(root)
        previous = baseline.snapshot.entries[address].value(field)
        fields = {field: replacement_patch(previous, value)}
        result = save_batch(root, baseline, inspected(baseline.snapshot, address, "patch", fields))
        assert result.can_save, result.findings
        return
    snapshot = load(root)
    entry = snapshot.entries[address]
    snapshot.history = replace(
        snapshot.history,
        content={
            **snapshot.history.content,
            fingerprint(record_data(entry)): Record(record_data(entry)),
        },
    )
    entry.write(field, value)
    persist_snapshot(root, snapshot)


def replacement_patch(before: Value, after: Value) -> Value:
    if not isinstance(after, dict) or not isinstance(before, dict):
        return after
    return {key: replacement_patch(before.get(key), after.get(key)) for key in before.keys() | after.keys()}


def choose(root, option, *, decision="decision/policy", seen=None):
    display = review_cards(load(root), [decision])
    return answer_batch(
        root,
        [{"decision": decision, "option": option}],
        seen or display.fingerprint,
        said="Use the selected policy.",
        by="owner",
    )


@LAYOUTS
def test_pet_shop_long_short_long_keeps_three_immutable_receipts(tmp_path, layout):
    root = copytree(Path("tests/fixtures/v3/pet-shop"), tmp_path / layout)
    retained = {}
    for option, amount in (("long", 5), ("short", 3), ("long", 5)):
        result = choose(root, option, decision="decision/hold-policy")
        assert result.can_save, result.findings
        snapshot = load(root)
        assert not snapshot.errors
        assert snapshot.entries["parameter/hold"].value("value") == amount
        assert len(effective_answers(snapshot)) == 1
        for key, data in retained.items():
            assert record_data(snapshot.history.events[key]) == data
        retained = {key: record_data(event) for key, event in snapshot.history.events.items()}
        for key, event in snapshot.history.events.items():
            assert event.value("binding") == answer_binding(key, record_data(event))
    assert len(retained) == 3


@LAYOUTS
@pytest.mark.parametrize("baseline", [None, "Original description."])
def test_omitted_old_field_returns_to_reviewed_baseline(tmp_path, layout, baseline):
    root = tmp_path / layout
    snapshot = shop()
    if baseline is not None:
        snapshot.entries["parameter/hold"].write("says", baseline)
    snapshot.entries["decision/policy"].write(
        "options",
        [
            {"id": "old", "sets": {"parameter/hold": {"value": 3, "says": "Chosen description."}}},
            {"id": "new", "sets": {"parameter/hold": {"value": 7}}},
        ],
    )
    persist_snapshot(root, snapshot)
    assert choose(root, "old").can_save
    result = choose(root, "new")
    assert result.can_save, result.findings
    live = load(root).entries["parameter/hold"]
    assert live.has("says") is (baseline is not None)
    if baseline is not None:
        assert live.value("says") == baseline
    assert live.value("unit") == "days"


@LAYOUTS
def test_owner_same_option_answer_is_a_confirmation_that_changes_no_content(tmp_path, layout):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    assert choose(root, "three").can_save
    before = {address: record_data(entry) for address, entry in load(root).entries.items() if address != "decision/policy"}
    events = len(load(root).history.events)
    result = choose(root, "three")
    assert result.can_save, result.findings
    loaded = load(root)
    assert len(loaded.history.events) == events + 1
    assert {address: record_data(entry) for address, entry in loaded.entries.items() if address != "decision/policy"} == before
    assert choose(root, "five").can_save  # a switch still works on the confirmed chain
    assert choose(root, "three").can_save


@LAYOUTS
def test_disclosed_independent_edit_survives_and_later_edit_stales_card(tmp_path, layout):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    assert choose(root, "three").can_save
    edit(root, "parameter/hold", "says", "An independent description.")
    display = review_cards(load(root), ["decision/policy"])
    assert "An independent description." in display.render()
    result = choose(root, "five", seen=display.fingerprint)
    assert result.can_save, result.findings
    assert load(root).entries["parameter/hold"].text("says") == "An independent description."
    display = review_cards(load(root), ["decision/policy"])
    edit(root, "parameter/hold", "says", "A later description.")
    before = files(root)
    result = choose(root, "three", seen=display.fingerprint)
    assert not result.can_save
    assert any(f.check == "R2" for f in result.findings)
    assert files(root) == before


@LAYOUTS
@pytest.mark.parametrize("conflict", ["hidden-edit", "competing-answer"])
def test_hidden_displacement_and_competing_prescriptions_are_atomic(tmp_path, layout, conflict):
    root = tmp_path / layout
    snapshot = shop()
    snapshot.add(
        Record({"kind": "decision", "id": "other", "area": "shop", "options": [{"id": "keep", "sets": {"parameter/hold": {"value": 3}}}]})
    )
    persist_snapshot(root, snapshot)
    assert choose(root, "three").can_save
    if conflict == "competing-answer":
        snapshot = load(root)
        record_answer(snapshot, "decision/other", "keep", identity="competitor", synthetic=True)
        persist_snapshot(root, snapshot)
    else:
        edit(root, "parameter/hold", "value", 9, corrupt=True)
    before = files(root)
    result = choose(root, "five")
    assert not result.can_save, result.findings
    assert files(root) == before


@LAYOUTS
@pytest.mark.parametrize("removal", ["field", "target"])
def test_switch_null_removes_exactly_its_target_and_reserves_once(tmp_path, layout, removal):
    root = tmp_path / layout
    snapshot = shop()
    snapshot.entries["decision/policy"].write(
        "options",
        [
            {"id": "old", "sets": {"parameter/hold": {"value": 3}}},
            {"id": "remove", "sets": {"parameter/hold": {"unit": None} if removal == "field" else None}},
        ],
    )
    persist_snapshot(root, snapshot)
    assert choose(root, "old").can_save
    result = choose(root, "remove")
    assert result.can_save, result.findings
    snapshot = load(root)
    assert not snapshot.errors
    if removal == "field":
        assert not snapshot.entries["parameter/hold"].has("unit")
        assert snapshot.entries["parameter/hold"].value("value") == 5
    else:
        assert "parameter/hold" not in snapshot.entries
        assert snapshot.reserved_ids == frozenset({"hold"})
        assert len(snapshot.history.events) == 2
        before = files(root)
        result = choose(root, "old")
        assert not result.can_save
        assert any("restoring a retired identity" in f.text for f in result.findings)
        assert files(root) == before


@LAYOUTS
def test_unconditional_choice_closes_pending_answer(tmp_path, layout):
    root = tmp_path / layout
    snapshot = shop()
    record_answer(snapshot, "decision/policy", "three", pending=True)
    persist_snapshot(root, snapshot)
    result = choose(root, "five")
    assert result.can_save, result.findings
    assert load(root).entries["parameter/hold"].value("value") == 5
    assert len(effective_answers(load(root))) == 1


@LAYOUTS
def test_moved_creator_review_preserves_placement_and_sibling_cannot_move(tmp_path, layout):
    root = tmp_path / layout
    saved_creation(root)
    baseline = read_baseline(root)
    moved = save_batch(root, baseline, inspected(baseline.snapshot, FRESH, "move", {"area": "shop"}))
    assert moved.can_save, moved.findings
    assert 'parameter/fresh.area: "shop" -> "work"' not in review_cards(load(root), ["decision/policy"]).render()
    edit(
        root,
        "decision/policy",
        "options",
        [
            {"id": "choose", "sets": {FRESH: CREATED}},
            {"id": "sibling", "sets": {FRESH: CREATED}},
            {"id": "keep-placement"},
        ],
    )
    display = review_cards(load(root), ["decision/policy"]).render()
    assert 'parameter/fresh.area: "shop" -> "work"' not in display
    before = files(root)
    result = choose(root, "sibling")
    assert not result.can_save
    assert any("sibling option would move placement" in f.text for f in result.findings)
    assert files(root) == before
    edit(
        root,
        "decision/policy",
        "options",
        [{"id": "choose", "sets": {FRESH: CREATED}}, {"id": "sibling"}, {"id": "keep-placement"}],
    )
    result = choose(root, "keep-placement")
    assert result.can_save, result.findings
    assert load(root).entries[FRESH].text("area") == "shop"
    assert len(load(root).history.events) == 3


@LAYOUTS
@pytest.mark.parametrize("second", ["keep", "missing", "conflict", "stale"])
def test_switch_and_first_answer_publish_together_or_neither(tmp_path, layout, second):
    root = tmp_path / layout
    snapshot = shop()
    snapshot.add(
        Record(
            {
                "kind": "decision",
                "id": "other",
                "area": "shop",
                "options": [
                    {"id": "keep"},
                    {"id": "conflict", "sets": {"parameter/hold": {"value": 9}}},
                ],
            }
        )
    )
    persist_snapshot(root, snapshot)
    assert choose(root, "three").can_save
    display = review_cards(load(root), ["decision/policy", "decision/other"])
    if second == "stale":
        snapshot = load(root)
        snapshot.entries["decision/other"].write("says", "A changed question.")
        persist_snapshot(root, snapshot)
    before = files(root)
    choices: Value = [
        {"decision": "decision/policy", "option": "five"},
        {"decision": "decision/other", "option": "keep" if second == "stale" else second},
    ]
    result = answer_batch(root, choices, display.fingerprint, said="Use both choices.", by="owner")
    if second == "keep":
        assert result.can_save, result.findings
        assert len(effective_answers(load(root))) == 2
        assert load(root).entries["parameter/hold"].value("value") == 5
    else:
        assert not result.can_save
        assert files(root) == before


@LAYOUTS
def test_agent_cannot_switch_owner_answer_through_cli(tmp_path, capsys, layout):
    root = tmp_path / layout
    persist_snapshot(root, granted_shop())
    assert choose(root, "three").can_save
    before = files(root)
    display = review_cards(load(root), ["decision/policy"])
    assert (
        run(
            [
                "answer",
                str(root),
                "decision/policy",
                "five",
                "--seen",
                display.fingerprint,
                "--said",
                "Use five days.",
                "--by",
                "agent",
                "--delegated",
                "permission",
            ]
        )
        == 3
    )
    assert "agent answers cannot replace owner answer" in capsys.readouterr().out
    assert files(root) == before


@LAYOUTS
@pytest.mark.parametrize("case", ["missing", "ambiguous"])
def test_effective_predecessor_must_exist_and_be_unique(tmp_path, layout, case):
    root = tmp_path / layout
    snapshot = shop()
    if case == "ambiguous":
        record_answer(snapshot, "decision/policy", "three", identity="first", synthetic=True)
        record_answer(snapshot, "decision/policy", "five", identity="second", synthetic=True)
    else:
        snapshot.entries["decision/policy"].write("options", [{"id": "keep"}, {"id": "other"}])
        snapshot.add(
            Record(
                {
                    "kind": "decision",
                    "id": "displace",
                    "area": "shop",
                    "options": [
                        {"id": "choose", "sets": {"decision/policy": {"says": "How long is a hold?"}}},
                    ],
                }
            )
        )
        record_answer(snapshot, "decision/policy", "keep", identity="first", synthetic=True)
        event = record_answer(snapshot, "decision/displace", "choose", identity="second", synthetic=True)
        data = record_data(event)
        data["supersedes"] = [{"event": "first", "target": "decision/policy", "fields": [["options", "keep"]]}]
        events = {**{key: record_data(value) for key, value in snapshot.history.events.items()}, "second": data}
        snapshot.history = History({key: Record(value) for key, value in resealed(events).items()}, snapshot.history.content)
    persist_snapshot(root, snapshot)
    before = files(root)
    result = choose(root, "three" if case == "ambiguous" else "other")
    assert not result.can_save
    assert any(f"{case} effective predecessor" in f.text for f in result.findings)
    assert files(root) == before


@LAYOUTS
def test_nested_sparse_restoration_keeps_independent_siblings(tmp_path, layout):
    root = tmp_path / layout
    snapshot = shop()
    snapshot.add(
        Record(
            {
                "kind": "term",
                "id": "animal",
                "area": "shop",
                "facts": {
                    "name": {"says": "Original name.", "reads": []},
                    "age": {"says": "Original age."},
                },
            }
        )
    )
    snapshot.entries["decision/policy"].write(
        "options",
        [
            {"id": "old", "sets": {"term/animal": {"facts": {"name": {"says": "Chosen name.", "source": "actor/keeper"}}}}},
            {"id": "new", "sets": {"term/animal": {"facts": {"age": {"says": "Chosen age."}}}}},
        ],
    )
    snapshot.add(Record({"kind": "actor", "id": "keeper", "area": "shop", "nature": "human"}))
    persist_snapshot(root, snapshot)
    result = choose(root, "old")
    assert result.can_save, result.findings
    edit(
        root,
        "term/animal",
        "facts",
        {
            "name": {"says": "Chosen name.", "source": "actor/keeper", "reads": []},
            "age": {"says": "An independent age."},
            "color": {"says": "An independent color."},
        },
    )
    result = choose(root, "new")
    assert result.can_save, result.findings
    facts = record_data(load(root).entries["term/animal"])["facts"]
    assert facts == {
        "name": {"says": "Original name.", "reads": []},
        "age": {"says": "Chosen age."},
        "color": {"says": "An independent color."},
    }


@LAYOUTS
@pytest.mark.parametrize("tamper", ["unnamed", "unrelated-after"])
def test_incoming_switch_cannot_hide_or_forge_displacement(tmp_path, monkeypatch, layout, tamper):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    assert choose(root, "three").can_save
    original = answers.answer_data
    literal = record_data(load(root).entries["parameter/hold"])

    def hidden(*args, **kwargs):
        data, retained = original(*args, **kwargs)
        if tamper == "unnamed":
            data["supersedes"] = []
        else:
            value = {**literal, "value": 5, "says": "Hidden replacement."}
            ref = fingerprint(value)
            after = data["after"]
            assert isinstance(after, dict)
            after["parameter/hold"] = ref
            retained[ref] = value
        return data, retained

    monkeypatch.setattr(answers, "answer_data", hidden)
    before = files(root)
    result = choose(root, "five")
    assert not result.can_save
    assert files(root) == before


@LAYOUTS
def test_card_discloses_lost_accepts_defers_and_delegates(tmp_path, layout):
    root = tmp_path / layout
    snapshot = shop()
    companion = delegate()
    accepts = companion.entries["decision/follow-up"].options()[2].value("accepts")
    for address, entry in companion.entries.items():
        if address != "decision/follow-up":
            snapshot.add(entry)
    snapshot.entries["decision/policy"].write(
        "options",
        [
            {
                "id": "old",
                "sets": {"parameter/hold": {"value": 3}},
                "accepts": accepts,
                "defers": ["parameter/hold"],
                "delegates": {"targets": ["area/shop"], "when": {"text": "Reversible work."}},
            },
            {"id": "new"},
        ],
    )
    persist_snapshot(root, snapshot)
    result = choose(root, "old")
    assert result.can_save, result.findings
    rendered = review_cards(load(root), ["decision/policy"]).render()
    for word in ("accepts", "defers", "delegates"):
        assert f"lost {word}:" in rendered
    assert "reverted: parameter/hold.value: 3 -> 5" in rendered
    assert "retained: parameter/hold.unit:" in rendered
    assert "Displaced paths:" in rendered
    result = choose(root, "new")
    assert result.can_save, result.findings
    answer = next(a for a in effective_answers(load(root)) if a.decision == "decision/policy")
    assert not any(answer.option.has(name) for name in ("accepts", "defers", "delegates"))


@LAYOUTS
def test_superseded_creator_does_not_conflict_with_a_recreation(tmp_path, layout):
    root = tmp_path / layout
    snapshot = saved_creation(root)
    original = record_data(snapshot.history.events["accepted"])
    second = {
        **original,
        "follows": [{"event": "accepted", "target": target} for target in Record(original).child("base").data],
        "supersedes": [
            {"event": "accepted", "target": FRESH, "fields": []},
            {"event": "accepted", "target": "decision/policy", "fields": [["options", "choose"]]},
        ],
    }
    snapshot.history = History(
        {**snapshot.history.events, "replacement": Record(resealed({"replacement": second})["replacement"])}, snapshot.history.content
    )
    snapshot.add(Record({"kind": "decision", "id": "other", "area": "work", "options": [{"id": "keep"}]}))
    persist_snapshot(root, snapshot)
    result = choose(root, "keep", decision="decision/other")
    assert result.can_save, result.findings
    assert not load(root).errors


@LAYOUTS
@pytest.mark.parametrize("creation", ["entry", "part"])
def test_reversing_creation_reserves_loss_in_the_answer_exactly_once(tmp_path, layout, creation):
    root = tmp_path / layout
    snapshot = shop()
    patch: Value
    if creation == "entry":
        target = FRESH
        patch = CREATED
    else:
        snapshot.add(Record({"kind": "term", "id": "animal", "area": "shop"}))
        target = "term/animal"
        patch = {"facts": {"age": {"says": "Its age."}}}
    snapshot.entries["decision/policy"].write("options", [{"id": "old", "sets": {target: patch}}, {"id": "new"}])
    persist_snapshot(root, snapshot)
    result = choose(root, "old")
    assert result.can_save, result.findings
    result = choose(root, "new")
    assert result.can_save, result.findings
    snapshot = load(root)
    assert not snapshot.errors
    assert len(snapshot.history.events) == 2
    if creation == "entry":
        assert FRESH not in snapshot.entries
        assert "fresh" in snapshot.reserved_ids
    else:
        assert not snapshot.entries[target].has("facts")
        assert snapshot.reserved_parts


@LAYOUTS
def test_switch_restores_an_effect_on_the_owning_decision(tmp_path, layout):
    root = tmp_path / layout
    snapshot = shop()
    original = snapshot.entries["decision/policy"].text("says")
    snapshot.entries["decision/policy"].write(
        "options",
        [
            {"id": "old", "sets": {"decision/policy": {"says": "A changed question."}}},
            {"id": "new"},
        ],
    )
    persist_snapshot(root, snapshot)
    assert choose(root, "old").can_save
    result = choose(root, "new")
    assert result.can_save, result.findings
    snapshot = load(root)
    assert snapshot.entries["decision/policy"].text("says") == original
    assert len(effective_answers(snapshot)) == 1
    assert len(snapshot.history.events) == 2


@LAYOUTS
@pytest.mark.parametrize("independent", [False, True])
def test_card_discloses_restoration_of_empty_mapping_presence(tmp_path, layout, independent):
    root = tmp_path / layout
    snapshot = shop()
    snapshot.add(Record({"kind": "term", "id": "animal", "area": "shop"}))
    if independent:
        snapshot.entries["term/animal"].write("facts", {"name": {"says": "Original name."}})
    snapshot.entries["decision/policy"].write(
        "options",
        [
            {"id": "old", "sets": {"term/animal": {"facts": {}}}},
            {"id": "new"},
        ],
    )
    persist_snapshot(root, snapshot)
    assert choose(root, "old").can_save
    if independent:
        edit(root, "term/animal", "facts", {})
    rendered = review_cards(load(root), ["decision/policy"]).render()
    classification = "retained" if independent else "reverted"
    assert f"{classification}: term/animal.facts: {{}} ->" in rendered
    result = choose(root, "new")
    assert result.can_save, result.findings
    assert load(root).entries["term/animal"].has("facts") is independent
    if independent:
        assert load(root).entries["term/animal"].value("facts") == {}
