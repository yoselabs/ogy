"""Owner choice transactions through the real writer (ogy-f51g)."""

from pathlib import Path
from shutil import copy2, copytree
from typing import cast

import any_yaml
import pytest
from tests.snapshot_templates import copy_template
from tests.test_v3_authority import area_grant, command_answer, command_put
from tests.test_v3_mutations import inspected
from tests.test_v3_receipts import persist_snapshot, shop
from tests.test_v3_review_cards import delegate
from tests.v3_records import record_answer

from ogy.v3 import answers, writer
from ogy.v3.answers import answer_batch
from ogy.v3.assignments import effective_answers
from ogy.v3.fingerprints import fingerprint
from ogy.v3.history_events import answer_binding, read_event, seal_answer
from ogy.v3.model import Record, Value, record_data
from ogy.v3.receipt_records import receipt_meaning
from ogy.v3.receipts import locked_review
from ogy.v3.review_cards import review_cards
from ogy.v3.snapshot import Snapshot, base_path, load
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch


def files(root):
    return {str(path.relative_to(root)): path.read_bytes() for path in root.rglob("*") if path.is_file()}


def retained_content(snapshot: Snapshot) -> dict[str, Value]:
    used = {
        ref
        for event in snapshot.history.events.values()
        for side in ("before", "after")
        for ref in event.child(side).data.values()
        if isinstance(ref, str)
    }
    return {
        ref: record_data(entry)
        for entry in (*snapshot.history.content.values(), *snapshot.entries.values())
        if (ref := fingerprint(record_data(entry))) in used
    }


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("arrival", ["new", "move"])
def test_area_grant_answer_uses_visibly_reviewed_membership(tmp_path, capsys, layout, arrival):
    """ogy-31e11: Given a review, arrivals invalidate it before authority can expand."""
    root = tmp_path / layout
    area_grant(root, answered=False)
    fields = {"area": "work", "options": [{"id": "keep"}]}
    if arrival == "move":
        command_put(root, {"members": [{"address": "decision/c", "create": fields}], "inspection": {"absent": ["decision/c"]}})
    stale = review_cards(load(root), ["decision/grant"])
    if arrival == "move":
        command_put(root, inspected(load(root), "decision/c", "move", {"area": "shop"}))
    else:
        fields["area"] = "shop"
        command_put(root, {"members": [{"address": "decision/c", "create": fields}], "inspection": {"absent": ["decision/c"]}})
    before = files(root)
    capsys.readouterr()
    assert command_answer(root, "decision/grant", "allow", meaning=stale.fingerprint) == 3
    assert "R2: review changed; display it again" in capsys.readouterr().out
    assert files(root) == before
    fresh = review_cards(load(root), ["decision/grant"])
    assert "Area grant allow area/shop decisions: decision/c, decision/policy" in fresh.render()
    assert fresh.fingerprint != stale.fingerprint
    assert command_answer(root, "decision/grant", "allow", meaning=fresh.fingerprint) == 0
    current = load(root)
    permission = next(key for key, event in current.history.events.items() if event.text("operation") == "answer")
    assert current.history.events[permission].child("area_members").strings("area/shop") == ["decision/c", "decision/policy"]
    assert command_answer(root, "decision/c", "keep", by="agent", delegated=permission) == 0


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("chosen", ["empty", "both"])
def test_area_grant_review_shows_each_option_and_empty_area(tmp_path, layout, chosen):
    """ogy-31e11: Every alternative exposes its boundary, including empty areas."""
    snapshot = shop()
    snapshot.add(Record({"kind": "area", "id": "empty", "area": "empty"}))
    snapshot.add(Record({"kind": "area", "id": "shop", "area": "shop"}))
    snapshot.entries["decision/policy"].write(
        "options",
        [
            {"id": "empty", "delegates": {"targets": ["area/empty"]}},
            {"id": "both", "delegates": {"targets": ["area/shop", "area/empty"]}},
        ],
    )
    display = review_cards(snapshot, ["decision/policy"])
    for line in ("empty area/empty decisions: none", "both area/empty decisions: none", "both area/shop decisions: decision/policy"):
        assert f"Area grant {line}" in display.render()
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    assert command_answer(root, "decision/policy", chosen) == 0
    current = load(root)
    assert not current.errors
    event = next(event for event in current.history.events.values() if event.text("operation") == "answer")
    expected = {"area/empty": [], **({"area/shop": ["decision/policy"]} if chosen == "both" else {})}
    assert event.child("area_members").data == expected


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("damage", ["membership", "display"])
def test_area_grant_receipt_boundary_matches_its_display(tmp_path, layout, damage):
    """ogy-31e11: Resealing structured membership cannot change what the owner saw."""
    root = tmp_path / layout
    permission = area_grant(root)
    snapshot = load(root)
    event = record_data(snapshot.history.events[permission])
    receipt = Record(event).child("receipt").data
    card = Record(receipt).child("display").records("cards")[0].data
    if damage == "membership":
        card["area_members"] = {"allow": {"area/shop": ["decision/revoke"]}}
    else:
        card["lines"] = [line for line in Record(card).strings("lines") if not line.startswith("  Area grant ")]
    receipt["display"] = {"header": Record(receipt).child("display").text("header"), "cards": [card]}
    receipt["meaning"] = receipt_meaning(receipt)
    event["receipt"] = receipt
    with pytest.raises(ValueError, match="reviewed area membership differs from display"):
        read_event(permission, seal_answer(permission, event))


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("operation", ["review", "answer"])
@pytest.mark.parametrize("alias", [False, True])
def test_relative_repository_and_parent_alias_share_answer_identity(repo, monkeypatch, layout, operation, alias):
    """ogy-fqcen: review and answer resolve --repo and parent links exactly like readers."""
    root = repo / layout
    persist_snapshot(root, shop())
    meaning = review_cards(load(root), ["decision/policy"]).fingerprint
    monkeypatch.chdir(repo.parent)
    selected = Path(repo.name)
    spelling = Path(layout)
    if alias:
        physical = repo / "physical"
        (physical / "nested").mkdir(parents=True)
        (repo / "link").symlink_to(physical / "nested", target_is_directory=True)
        physical_shop = shop()
        physical_shop.entries["parameter/hold"].write("value", 417)
        persist_snapshot(physical / layout, physical_shop)
        root = physical / layout
        meaning = review_cards(load(root), ["decision/policy"]).fingerprint
        assert meaning != review_cards(load(repo / layout), ["decision/policy"]).fingerprint
        spelling = Path("link") / ".." / layout
    if operation == "review":
        with locked_review(spelling, ["decision/policy"], meaning, by="owner", repository=selected) as receipt:
            assert receipt["meaning"] == meaning
    else:
        result = answer_batch(
            spelling,
            [{"decision": "decision/policy", "option": "three"}],
            meaning,
            said="Use three days.",
            by="owner",
            repository=selected,
        )
        assert result.can_save, result.findings
        assert load(root).entries["parameter/hold"].value("value") == 3
        if alias:
            assert load(repo / layout).entries["parameter/hold"].value("value") != 3


def test_effective_fixture_uses_the_production_answer_builder(monkeypatch):
    """ogy-pwb9: ordinary fixtures exercise the same transition builder as live answers."""
    built = []
    original = answers.answer_data

    def build(*args, **kwargs):
        data, content = original(*args, **kwargs)
        built.append(data)
        return data, content

    monkeypatch.setattr(answers, "answer_data", build)
    event = record_answer(shop(), "decision/policy", "three")
    assert len(built) == 1
    assert event.value("before") == built[0]["before"]
    assert event.value("after") == built[0]["after"]


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_single_answer_publishes_once_and_imports(tmp_path, layout):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    snapshot = load(root)
    display = review_cards(snapshot, ["decision/policy"])
    result = answer_batch(
        root, [{"decision": "decision/policy", "option": "three"}], display.fingerprint, said="Use three days.", by="owner"
    )
    assert result.can_save, result.findings
    loaded = load(root)
    assert not loaded.errors
    assert loaded.entries["parameter/hold"].value("value") == 3
    assert len(effective_answers(loaded)) == 1
    for identity, event in loaded.history.events.items():
        assert event.value("binding") == answer_binding(identity, record_data(event))
        assert event.text("said") == "Use three days."
    fresh = tmp_path / "import" / layout
    persist_snapshot(fresh, snapshot, history=False)
    imported = save_batch(
        fresh,
        read_baseline(fresh),
        {"members": [], "inspection": {}},
        events={key: record_data(event) for key, event in loaded.history.events.items()},
        content=retained_content(loaded),
    )
    assert imported.can_save, imported.findings
    assert not load(fresh).errors
    again = answer_batch(
        root,
        [{"decision": "decision/policy", "option": "five"}],
        review_cards(loaded, ["decision/policy"]).fingerprint,
        said="Use five days.",
        by="owner",
    )
    assert again.can_save, again.findings
    assert load(root).entries["parameter/hold"].value("value") == 5
    assert len(effective_answers(load(root))) == 1


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_bound_notification_and_deadline_publish_together(tmp_path, layout):
    root = tmp_path / layout
    persist_snapshot(root, delegate())
    snapshot = load(root)
    fills: dict[str, dict[str, Value]] = {"decision/follow-up": {"duration": 10}}
    display = review_cards(snapshot, ["decision/follow-up"], fills=fills)
    result = answer_batch(
        root,
        [{"decision": "decision/follow-up", "option": "notify", "fills": fills["decision/follow-up"]}],
        display.fingerprint,
        said="Notify within ten minutes.",
        by="owner",
    )
    assert result.can_save, result.findings
    loaded = load(root)
    assert not loaded.errors
    assert loaded.entries["parameter/deadline"].value("value") == 10
    assert effective_answers(loaded)[0].option.text("id") == "notify"


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_one_stale_card_rejects_entire_batch(tmp_path, layout):
    root = tmp_path / layout
    snapshot = shop()
    snapshot.add(Record({"kind": "decision", "id": "other", "area": "shop", "options": [{"id": "keep"}]}))
    persist_snapshot(root, snapshot)
    choices = [{"decision": "decision/policy", "option": "three"}, {"decision": "decision/other", "option": "keep"}]
    display = review_cards(load(root), [choice["decision"] for choice in choices])
    snapshot.entries["decision/other"].write("says", "Changed question.")
    persist_snapshot(root, snapshot)
    before = files(root)
    result = answer_batch(root, cast("Value", choices), display.fingerprint, said="Choose both.", by="owner")
    assert not result.can_save
    assert any(finding.check == "R2" for finding in result.findings)
    assert files(root) == before


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("second", ["keep", "missing", "conflict"])
def test_batch_is_published_whole_or_not_at_all(tmp_path, layout, second):
    root = tmp_path / layout
    snapshot = shop()
    snapshot.add(
        Record(
            {
                "kind": "decision",
                "id": "other",
                "area": "shop",
                "options": [{"id": "keep"}, {"id": "conflict", "sets": {"parameter/hold": {"value": 9}}}],
            }
        )
    )
    persist_snapshot(root, snapshot)
    choices: Value = [
        {"decision": "decision/policy", "option": "three", "said": "Use three days."},
        {"decision": "decision/other", "option": second, "said": "Keep the remainder."},
    ]
    display = review_cards(load(root), ["decision/policy", "decision/other"])
    before = files(root)
    result = answer_batch(root, choices, display.fingerprint, by="owner")
    if second != "keep":
        assert not result.can_save, result.findings
        assert files(root) == before
        return
    assert result.can_save, result.findings
    loaded = load(root)
    assert not loaded.errors
    assert len(effective_answers(loaded)) == 2
    assert {event.child("receipt").text("meaning") for event in loaded.history.events.values()} == {display.fingerprint}
    fresh = tmp_path / "import" / layout
    persist_snapshot(fresh, snapshot, history=False)
    imported = save_batch(
        fresh,
        read_baseline(fresh),
        {"members": [], "inspection": {}},
        events={key: record_data(event) for key, event in loaded.history.events.items()},
        content=retained_content(loaded),
    )
    assert imported.can_save, imported.findings
    assert len(effective_answers(load(fresh))) == 2


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize(
    "choices,said",
    [
        ([], "Yes."),
        (["yes"], "Yes."),
        ([{"decision": "decision/policy", "option": ""}], "Yes."),
        ([{"decision": "decision/policy", "option": "three"}], ""),
        ([{"decision": "decision/policy", "option": "three", "said": 3}], "Yes."),
        ([{"decision": "decision/policy", "option": "three", "fills": []}], "Yes."),
    ],
)
def test_ambiguous_or_malformed_answer_saves_nothing(tmp_path, layout, choices, said):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    before = files(root)
    result = answer_batch(root, cast("Value", choices), review_cards(load(root), ["decision/policy"]).fingerprint, said=said, by="owner")
    assert not result.can_save
    assert files(root) == before


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_answer_seal_refuses_activation_and_supersession_edits(tmp_path, layout):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    result = answer_batch(
        root,
        [{"decision": "decision/policy", "option": "three"}],
        review_cards(load(root), ["decision/policy"]).fingerprint,
        said="Use three days.",
        by="owner",
    )
    assert result.can_save, result.findings
    loaded = load(root)
    identity, event = next(iter(loaded.history.events.items()))
    for field, edited in (("condition", "pending"), ("supersedes", [{"event": identity, "target": "parameter/hold", "fields": []}])):
        data = record_data(event)
        data[field] = cast("Value", edited)
        any_yaml.replace(root / "history/events" / f"{identity}.yml", data)
        assert any("answer binding mismatch" in error.text for error in load(root).errors)
    any_yaml.replace(root / "history/events" / f"{identity}.yml", record_data(event))
    assert not load(root).errors


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_publication_failure_rolls_back_answer_and_effects(tmp_path, monkeypatch, layout):
    root = tmp_path / layout
    persist_snapshot(root, delegate())
    fills: dict[str, dict[str, Value]] = {"decision/follow-up": {"duration": 10}}
    display = review_cards(load(root), ["decision/follow-up"], fills=fills)
    before = files(tmp_path)

    def fail(*args, **kwargs):
        message = "injected publication verification failure"
        raise ValueError(message)

    monkeypatch.setattr(writer, "reload_candidate", fail)
    result = answer_batch(
        root,
        [{"decision": "decision/follow-up", "option": "notify", "fills": fills["decision/follow-up"]}],
        display.fingerprint,
        said="Notify within ten minutes.",
        by="owner",
    )
    assert not result.can_save
    assert files(tmp_path) == before
    assert not load(root).history.events


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_every_choice_is_final_before_any_answer_is_sealed(tmp_path, monkeypatch, layout):
    root = tmp_path / layout
    snapshot = shop()
    snapshot.add(Record({"kind": "decision", "id": "other", "area": "shop", "options": [{"id": "keep"}]}))
    persist_snapshot(root, snapshot)
    display = review_cards(load(root), ["decision/policy", "decision/other"])
    sealed = []
    original = answers.new_event

    def seal(data):
        sealed.append(data)
        return original(data)

    monkeypatch.setattr(answers, "new_event", seal)
    result = answer_batch(
        root,
        [{"decision": "decision/policy", "option": "three"}, {"decision": "decision/other", "option": "missing"}],
        display.fingerprint,
        said="Choose both.",
        by="owner",
    )
    assert not result.can_save
    assert not sealed


def timed_capture(root: Path, _variant: str) -> None:
    copytree(Path("evals/T1-capture/sol/entries"), root)
    copy2(Path("evals/T1-capture/sol/base.yml"), base_path(root))
    snapshot = load(root)
    options = [record_data(option) for option in snapshot.entries["decision/result-timing"].options()]
    options[0]["sets"] = {"parameter/follow-up-deadline": {"value": {"fill": "duration"}, "unit": "seconds"}}
    snapshot.entries["decision/result-timing"].write("options", cast("Value", options))
    persist_snapshot(root, snapshot)


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_fresh_t1_notification_and_bound_deadline_answer_batch(tmp_path, layout):
    root = tmp_path / layout
    copy_template(root, timed_capture)
    cards = ["decision/result-responsibility", "decision/result-timing"]
    fills: dict[str, dict[str, Value]] = {"decision/result-timing": {"duration": 600}}
    display = review_cards(load(root), cards, fills=fills)
    result = answer_batch(
        root,
        [
            {"decision": cards[0], "option": "notify", "said": "Deliver reports to the coordinator and detect silence independently."},
            {"decision": cards[1], "option": "bounded", "fills": fills[cards[1]], "said": "Set a ten minute deadline."},
        ],
        display.fingerprint,
        by="owner",
    )
    assert result.can_save, result.findings
    loaded = load(root)
    assert not loaded.errors
    assert loaded.entries["parameter/follow-up-deadline"].value("value") == 600
    assert {(answer.decision, answer.option.text("id")) for answer in effective_answers(loaded)} == {
        (cards[0], "notify"),
        (cards[1], "bounded"),
    }


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("target", ["parameter/hold", "parameter/other"])
@pytest.mark.parametrize("recreate", [False, True])
def test_reviewed_removal_retains_content_and_reserves_identity_once(tmp_path, layout, target, recreate):
    """ogy-bk04: new retirements take effect after their reviewed removal is projected."""
    root = tmp_path / layout
    snapshot = shop()
    if target == "parameter/other":
        snapshot.add(Record({"kind": "parameter", "id": "other", "area": "shop", "value": 7}))
    original = record_data(snapshot.entries[target])
    snapshot.entries["decision/policy"].write("options", [{"id": "remove", "sets": {target: None}}])
    persist_snapshot(root, snapshot)
    display = review_cards(load(root), ["decision/policy"])
    result = answer_batch(
        root, [{"decision": "decision/policy", "option": "remove"}], display.fingerprint, said="Remove the parameter.", by="owner"
    )
    assert result.can_save, result.findings
    loaded = load(root)
    assert not loaded.errors
    assert target not in loaded.entries
    assert len(loaded.history.events) == 1
    identity = target.partition("/")[2]
    assert loaded.reserved_ids == frozenset({identity})
    event = next(iter(loaded.history.events.values()))
    assert event.child("after").value(target) is None
    before = event.child("before").text(target)
    assert record_data(loaded.history.content[before]) == original
    fresh = tmp_path / "import" / layout
    persist_snapshot(fresh, loaded if recreate else snapshot, history=False)
    batch: Value = (
        {"members": [{"address": target, "create": original}], "inspection": {"absent": [target]}}
        if recreate
        else {"members": [], "inspection": {}}
    )
    imported = save_batch(
        fresh,
        read_baseline(fresh),
        batch,
        events={key: record_data(value) for key, value in loaded.history.events.items()},
        content=retained_content(loaded),
    )
    if recreate:
        assert not imported.can_save
        assert not load(fresh).history.events
        return
    assert imported.can_save, imported.findings
    assert load(fresh).reserved_ids == frozenset({identity})
    repeated = save_batch(root, read_baseline(root), {"members": [], "inspection": {}})
    assert repeated.can_save, repeated.findings
    assert load(root).reserved_ids == frozenset({identity})


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("option", ["bounded", "unbounded", "exception"])
def test_every_t1_timing_option_uses_the_same_displayed_fills(tmp_path, layout, option):
    """ogy-yijj: fills belong to the whole displayed decision, even for an unchosen branch."""
    root = tmp_path / layout
    copy_template(root, timed_capture)
    snapshot = load(root)
    timing = snapshot.entries["decision/result-timing"]
    fills: dict[str, Value] = {"duration": 600}
    display = review_cards(snapshot, [timing.address], fills={timing.address: fills})
    result = answer_batch(
        root,
        [{"decision": timing.address, "option": option, "fills": fills}],
        display.fingerprint,
        said="Use the selected timing policy.",
        by="owner",
    )
    assert result.can_save, result.findings
    loaded = load(root)
    assert not loaded.errors
    assert effective_answers(loaded)[0].option.text("id") == option
    fresh = tmp_path / "import" / layout
    persist_snapshot(fresh, snapshot, history=False)
    imported = save_batch(
        fresh,
        read_baseline(fresh),
        {"members": [], "inspection": {}},
        events={key: record_data(value) for key, value in loaded.history.events.items()},
        content=retained_content(loaded),
    )
    assert imported.can_save, imported.findings
    assert not load(fresh).errors
