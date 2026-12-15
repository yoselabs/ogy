"""C15 receipts bind live review and validate retained history without rendering."""

from dataclasses import replace
from typing import TYPE_CHECKING, cast

import any_yaml
import pytest
from process_lock import LockHeldError
from tests.test_v3_review_cards import shop as review_shop
from tests.test_v3_writer import creates
from tests.v3_records import record_answer

from ogy.v3 import history_events
from ogy.v3 import receipts as receipts_module
from ogy.v3 import review_cards as cards_module
from ogy.v3.assignments import effective_answers, effective_snapshot
from ogy.v3.checks import check
from ogy.v3.fingerprints import fingerprint
from ogy.v3.history import History, validate_history
from ogy.v3.history_events import answer_binding, new_event, read_event, seal_answer
from ogy.v3.model import ApprovalClaim, EffectiveAnswer, Record, Value, literal_data, parse_fields, record_data
from ogy.v3.receipt_records import receipt_meaning
from ogy.v3.receipts import ReceiptError, locked_review
from ogy.v3.review_cards import review_cards
from ogy.v3.review_display import build_receipt
from ogy.v3.snapshot import Context, LoadError, Snapshot, load
from ogy.v3.storage import read_baseline
from ogy.v3.storage_lock import acquire
from ogy.v3.values import FillValue, Unresolved
from ogy.v3.work import Status, computed_work
from ogy.v3.writer import save_batch

if TYPE_CHECKING:
    from pathlib import Path


def value_at(value: Value, *keys: str | int) -> Value:
    for key in keys:
        if isinstance(key, str):
            assert isinstance(value, dict)
            value = value[key]
        else:
            assert isinstance(value, list)
            value = value[key]
    return value


def map_at(value: Value, *keys: str | int) -> dict[str, Value]:
    value = value_at(value, *keys)
    assert isinstance(value, dict)
    return value


def list_at(value: Value, *keys: str | int) -> list[Value]:
    value = value_at(value, *keys)
    assert isinstance(value, list)
    return value


def shop():
    snapshot = review_shop()
    policy = record_data(snapshot.entries["decision/hold"])
    policy["id"] = "policy"
    return Snapshot(entries={"parameter/hold": snapshot.entries["parameter/hold"], "decision/policy": Record(policy)})


def reviewed_account():
    snapshot = shop()
    snapshot.add(Record({"kind": "decision", "id": "other", "area": "shop", "says": "Another question?", "options": [{"id": "yes"}]}))
    receipt = build_receipt(review_cards(snapshot, ["decision/policy", "decision/other"]))
    event = record_data(record_answer(snapshot, "decision/policy", "three", identity="selected"))
    event["receipt"] = receipt
    return snapshot, event


def with_event(snapshot, event):
    return History(
        {**snapshot.history.events, "selected": read_event("selected", seal_answer("selected", event))},
        snapshot.history.content,
        snapshot.history.baseline,
    )


def write_shop(root: Path) -> Snapshot:
    snapshot = shop()
    for address, entry in snapshot.entries.items():
        any_yaml.replace(root / f"{address}.yml", record_data(entry))
    loaded = load(root)
    assert not loaded.errors
    return loaded


def persist_snapshot(root, snapshot, *, history=True):
    for address, entry in snapshot.entries.items():
        any_yaml.replace(root / f"{address}.yml", literal_data(record_data(entry)))
    if not history:
        return
    used = set()
    for identity, event in snapshot.history.events.items():
        any_yaml.replace(root / "history/events" / f"{identity}.yml", literal_data(record_data(event)))
        used.update(ref for side in ("before", "after") for ref in event.child(side).data.values() if isinstance(ref, str))
    for ref in used:
        entry = snapshot.history.content.get(ref)
        if entry:
            any_yaml.replace(root / "history/content" / f"{ref}.yml", literal_data(record_data(entry)))


def granted_shop():
    snapshot = shop()
    snapshot.add(
        Record(
            {
                "kind": "decision",
                "id": "grant",
                "area": "shop",
                "options": [{"id": "allow", "delegates": {"targets": ["decision/policy"], "when": {"text": "Only reversible changes."}}}],
            }
        )
    )
    record_answer(snapshot, "decision/grant", "allow", identity="permission")
    return snapshot


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("literal", [5, 3])
def test_shop_receipt_has_five_members_and_inline_display_with_five_day_baseline(tmp_path, literal, reverse, layout):
    snapshot = shop()
    first, second = ("z-five", "a-three") if reverse else ("a-five", "z-three")
    record_answer(snapshot, "decision/policy", "five", identity=first)
    five = fingerprint(record_data(snapshot.entries["parameter/hold"]))
    snapshot.entries["parameter/hold"].write("value", literal)
    display = review_cards(snapshot, ["decision/policy"])
    receipt = build_receipt(display)
    assert set(receipt) == {"cards", "meaning", "targets", "effects", "authority", "display"}
    assert receipt["meaning"] == display.fingerprint
    assert map_at(receipt, "targets")["parameter/hold"] == five
    assert map_at(receipt, "effects")["decision/policy#three"] == fingerprint(record_data(snapshot.entries["decision/policy"].options()[0]))
    assert map_at(receipt, "authority", "decision/policy")["owner"] == "owner"
    assert "  Authority:" in display.render()
    assert "Who did answer" not in display.render()
    event = record_answer(snapshot, "decision/policy", "three", identity=second, synthetic=True)
    data = record_data(event)
    data["supersedes"] = [
        {"event": first, "target": "parameter/hold", "fields": []},
        {"event": first, "target": "decision/policy", "fields": [["options", "five"]]},
    ]
    snapshot.history = History({**snapshot.history.events, second: read_event(second, seal_answer(second, data))}, snapshot.history.content)
    assert event.child("before").text("parameter/hold") == fingerprint(record_data(snapshot.entries["parameter/hold"]))
    validate_history(snapshot.history, snapshot.entries)
    snapshot.entries["parameter/hold"].write("value", 3)
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    loaded = load(root)
    assert not loaded.errors
    assert not any(finding.check == "C9d" for finding in check(loaded))
    assert effective_snapshot(loaded).entries["parameter/hold"].value("value") == 3
    assert [answer.id for answer in effective_answers(loaded) if answer.decision == "decision/policy"] == [second]


def test_card_fingerprint_is_position_free_but_meaning_preserves_card_order():
    snapshot, _ = reviewed_account()
    left = review_cards(snapshot, ["decision/policy", "decision/other"])
    right = review_cards(snapshot, ["decision/other", "decision/policy"])
    focused = review_cards(snapshot, ["decision/policy"])
    assert (
        left.card_fingerprints["decision/policy"]
        == right.card_fingerprints["decision/policy"]
        == focused.card_fingerprints["decision/policy"]
    )
    assert left.fingerprint != right.fingerprint


@pytest.mark.parametrize(
    "change", ["meaning", "line", "cards", "display-order", "missing-target", "baseline", "effect", "choice", "extra-member"]
)
def test_historical_receipt_tampering_is_refused(change):
    snapshot, event = reviewed_account()
    receipt = cast("dict[str, Value]", event["receipt"])
    if change == "meaning":
        receipt["meaning"] = "a" * 64
    elif change == "line":
        lines = list_at(receipt, "display", "cards", 0, "lines")
        first = lines[0]
        assert isinstance(first, str)
        lines[0] = first + " altered"
    elif change == "cards":
        list_at(receipt, "cards").reverse()
    elif change == "display-order":
        list_at(receipt, "display", "cards").reverse()
    elif change == "missing-target":
        del map_at(receipt, "targets")["parameter/hold"]
        list_at(receipt, "display", "cards", 0, "targets").remove("parameter/hold")
    elif change == "baseline":
        map_at(receipt, "targets")["parameter/hold"] = fingerprint({"value": 3})
    elif change == "effect":
        map_at(receipt, "effects")["decision/policy#three"] = fingerprint(record_data(snapshot.entries["decision/policy"].options()[1]))
    elif change == "choice":
        map_at(event, "choice")["decision"] = "decision/not-reviewed"
        unseen = {**record_data(snapshot.entries["decision/policy"]), "id": "not-reviewed"}
        snapshot.add(Record(unseen))
        for side in ("before", "after"):
            map_at(event, side)["decision/not-reviewed"] = fingerprint(unseen)
    else:
        receipt["unexpected"] = "no"
    if change not in {"meaning", "line", "baseline", "extra-member"}:
        receipt["meaning"] = receipt_meaning(receipt)
    expected = {
        "meaning": "receipt meaning mismatch",
        "line": "receipt meaning mismatch",
        "cards": "receipt cards differ from retained display order",
        "display-order": "receipt cards differ from retained display order",
        "missing-target": "receipt missing set target: parameter/hold",
        "baseline": "receipt meaning mismatch",
        "effect": "receipt effect differs from reviewed option",
        "choice": "answer decision is outside reviewed cards",
        "extra-member": "receipt requires five members and display",
    }
    with pytest.raises(ValueError, match=expected[change]) as refused:
        validate_history(with_event(snapshot, event), snapshot.entries)
    if change == "line":
        assert "decision/policy" in str(refused.value)


def test_historical_validation_never_rerenders_or_uses_current_authority(monkeypatch):
    snapshot, event = reviewed_account()

    def forbidden(*args, **kwargs):
        pytest.fail("historical validation must not render")

    monkeypatch.setattr(cards_module, "review_cards", forbidden)
    snapshot.entries["decision/policy"].write("says", "Changed after the answer.")
    validate_history(with_event(snapshot, event), snapshot.entries)


def test_effect_hash_is_cross_checked_against_reviewed_option_even_if_meaning_is_resealed():
    snapshot, event = reviewed_account()
    receipt = map_at(event, "receipt")
    map_at(receipt, "effects")["decision/policy#three"] = fingerprint({})
    receipt["meaning"] = receipt_meaning(receipt)
    with pytest.raises(ValueError, match="receipt effect differs from reviewed option"):
        validate_history(with_event(snapshot, event), snapshot.entries)


@pytest.mark.parametrize(
    "by,delegated,allowed",
    [
        ("owner", None, True),
        ("agent", "permission", True),
        ("agent", None, False),
        ("agent", "missing", False),
        ("agent", "rule/default-v1", False),
        ("owner", "permission", False),
    ],
)
def test_live_authority_checks_the_displayed_basis(tmp_path, by, delegated, allowed):
    snapshot = granted_shop()
    display = review_cards(snapshot, ["decision/policy"])
    for address, entry in snapshot.entries.items():
        any_yaml.replace(tmp_path / f"{address}.yml", record_data(entry))
    for ref, entry in snapshot.history.content.items():
        any_yaml.replace(tmp_path / "history/content" / f"{ref}.yml", record_data(entry))
    for key, entry in snapshot.history.events.items():
        any_yaml.replace(tmp_path / "history/events" / f"{key}.yml", record_data(entry))
    if allowed:
        with locked_review(tmp_path, ["decision/policy"], display.fingerprint, by=by, delegated=delegated) as receipt:
            assert map_at(receipt, "authority", "decision/policy", "grants", "permission")["when"] == {"text": "Only reversible changes."}
            with pytest.raises(LockHeldError):
                acquire(tmp_path, "another writer")
    else:
        expected = "owner answers cannot claim delegated authority" if by == "owner" else "missing displayed authority basis"
        with (
            pytest.raises(ReceiptError, match=f"R3: {expected}"),
            locked_review(tmp_path, ["decision/policy"], display.fingerprint, by=by, delegated=delegated),
        ):
            pytest.fail("must refuse")


@pytest.mark.parametrize("change", ["proposal", "target", "revision", "authority"])
def test_live_stale_review_refuses_with_fresh_card_fingerprints(tmp_path, change):
    snapshot = write_shop(tmp_path)
    display = review_cards(replace(snapshot, context=Context(revision="old")) if change == "revision" else snapshot, ["decision/policy"])
    if change == "proposal":
        data = record_data(snapshot.entries["decision/policy"])
        data["proposal"] = {"chose": "five"}
        any_yaml.replace(tmp_path / "decision/policy.yml", data)
    elif change == "target":
        data = record_data(snapshot.entries["parameter/hold"])
        data["value"] = 7
        any_yaml.replace(tmp_path / "parameter/hold.yml", data)
    elif change == "authority":
        snapshot = granted_shop()
        original = build_receipt(display)
        assert build_receipt(review_cards(snapshot, ["decision/policy"]))["authority"] != original["authority"]
        # A newly eligible authority changes the review even without changing policy.
        for address, entry in snapshot.entries.items():
            any_yaml.replace(tmp_path / f"{address}.yml", record_data(entry))
        for ref, entry in snapshot.history.content.items():
            any_yaml.replace(tmp_path / "history/content" / f"{ref}.yml", record_data(entry))
        for key, entry in snapshot.history.events.items():
            any_yaml.replace(tmp_path / "history/events" / f"{key}.yml", record_data(entry))
    with (
        pytest.raises(ReceiptError, match="R2: review changed; display it again") as refused,
        locked_review(tmp_path, ["decision/policy"], display.fingerprint, by="owner"),
    ):
        pytest.fail("must refuse")
    assert "decision/policy" in refused.value.card_fingerprints


@pytest.mark.parametrize("override", ["empty", "forged", "hypothetical", "approval"])
def test_receipt_builder_refuses_checker_only_views(override):
    snapshot = shop()
    if override == "hypothetical":
        snapshot.hypothetical = True
    elif override == "forged":
        snapshot.answers = (
            EffectiveAnswer("forged", "decision/policy", Record({"id": "three", "sets": {"parameter/hold": {"value": 3}}})),
        )
    elif override == "approval":
        snapshot.approval_claims = (ApprovalClaim("decision/policy", ((),)),)
    else:
        snapshot.answers = ()
    with pytest.raises(ValueError, match="receipt displays require durable history"):
        build_receipt(review_cards(snapshot, ["decision/policy"]))


def test_create_requires_absence_even_when_receipt_meaning_is_recomputed():
    snapshot = shop()
    snapshot.entries["decision/policy"].write("options", [{"id": "new", "sets": {"parameter/new": {"area": "shop", "value": 3}}}])
    event = record_data(record_answer(snapshot, "decision/policy", "new", identity="selected"))
    receipt = map_at(event, "receipt")
    assert map_at(receipt, "targets")["parameter/new"] is None
    map_at(receipt, "targets")["parameter/new"] = fingerprint({})
    receipt["meaning"] = receipt_meaning(receipt)
    with pytest.raises(ValueError, match="receipt absence differs from before"):
        validate_history(with_event(snapshot, event), snapshot.entries)


def test_missing_target_and_reordered_display_fail_even_when_resealed():
    for change in ("target", "order"):
        snapshot, event = reviewed_account()
        if change == "target":
            del map_at(event, "receipt", "targets")["parameter/hold"]
            list_at(event, "receipt", "display", "cards", 0, "targets").remove("parameter/hold")
        else:
            list_at(event, "receipt", "display", "cards").reverse()
        map_at(event, "receipt")["meaning"] = receipt_meaning(map_at(event, "receipt"))
        with pytest.raises(
            ValueError, match="receipt missing set target" if change == "target" else "receipt cards differ from retained display order"
        ):
            validate_history(with_event(snapshot, event), snapshot.entries)


def test_historical_agent_basis_is_bound_to_its_retained_authority():
    snapshot = granted_shop()
    event = record_data(record_answer(snapshot, "decision/policy", "three", identity="selected"))
    event.update(by="agent", delegated="permission")
    snapshot.history = with_event(snapshot, event)
    validate_history(snapshot.history, snapshot.entries)
    event["delegated"] = "not-reviewed"
    with pytest.raises(ValueError, match="missing displayed authority basis"):
        validate_history(with_event(snapshot, event), snapshot.entries)


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_later_grant_revocation_does_not_invalidate_an_answer_receipt(tmp_path, layout):
    snapshot = granted_shop()
    policy = snapshot.entries["decision/grant"]
    options = [record_data(option) for option in policy.options()]
    policy.write("options", [*options, {"id": "stop"}])
    event = record_data(record_answer(snapshot, "decision/policy", "three", identity="selected"))
    event.update(by="agent", delegated="permission")
    snapshot.history = with_event(snapshot, event)
    revoked = record_data(record_answer(snapshot, "decision/grant", "stop", identity="revoked", synthetic=True))
    revoked["supersedes"] = [{"event": "permission", "target": "decision/grant", "fields": [["options", "allow", "delegates"]]}]
    snapshot.history = History(
        {**snapshot.history.events, "revoked": read_event("revoked", seal_answer("revoked", revoked))}, snapshot.history.content
    )
    receipt = build_receipt(review_cards(snapshot, ["decision/policy"]))
    assert not map_at(receipt, "authority", "decision/policy")["grants"]
    validate_history(snapshot.history, snapshot.entries)
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    assert not load(root).errors


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_invalid_historical_receipt_is_an_integrity_error_on_load_and_import(tmp_path, layout):
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    snapshot = load(root)
    snapshot.add(Record({"kind": "decision", "id": "policy", "area": "work", "options": [{"id": "yes"}]}))
    any_yaml.replace(root / "decision/policy.yml", record_data(snapshot.entries["decision/policy"]))
    snapshot = load(root)
    event = record_data(record_answer(snapshot, "decision/policy", "yes", identity="bad"))
    map_at(event, "receipt")["meaning"] = "0" * 64
    event = seal_answer("bad", event)
    baseline = read_baseline(root)
    content: dict[str, Value] = {ref: record_data(entry) for ref, entry in snapshot.history.content.items()}
    imported = save_batch(root, baseline, {"members": [], "inspection": {}}, events={"bad": event}, content=content)
    assert not imported.can_save and any("receipt meaning mismatch" in f.text for f in imported.findings)
    any_yaml.replace(root / "history/events/bad.yml", event)
    assert any("receipt meaning mismatch" in error.text for error in load(root).errors)


@pytest.mark.parametrize("target,expected", [("decision/policy", True), ("area/shop", True), ("area/other", False)])
def test_display_lists_effective_grants_for_the_decision_or_its_area(target, expected):
    snapshot = shop()
    snapshot.add(Record({"kind": "area", "id": "shop", "area": "shop"}))
    when: dict[str, Value] = {"text": "Only if the owner is away.\nRetain this condition."}
    snapshot.add(
        Record(
            {
                "kind": "decision",
                "id": "grant",
                "area": "shop",
                "options": [{"id": "allow", "delegates": {"targets": [target], "when": when}}],
            }
        )
    )
    record_answer(snapshot, "decision/grant", "allow", identity="permission")
    receipt = build_receipt(review_cards(snapshot, ["decision/policy"]))
    grants = map_at(receipt, "authority", "decision/policy", "grants")
    assert ("permission" in grants) is expected
    if expected:
        assert map_at(grants, "permission")["when"] == when


def test_receipt_builder_refuses_a_snapshot_with_integrity_errors():
    snapshot = shop()
    snapshot.errors.append(LoadError("history", "Invalid history."))
    with pytest.raises(ValueError, match="receipt displays require durable history"):
        build_receipt(review_cards(snapshot, ["decision/policy"]))


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("reverse", [False, True])
def test_target_decision_review_survives_reversed_history_discovery(tmp_path, monkeypatch, layout, reverse):
    snapshot = shop()
    for identity in ("alpha", "beta"):
        record_answer(snapshot, "decision/policy", "five", identity=identity, synthetic=True)
    snapshot.add(
        Record({"kind": "decision", "id": "reviewer", "area": "shop", "applies_to": ["decision/policy"], "options": [{"id": "yes"}]})
    )
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    order = ("beta", "alpha") if reverse else ("alpha", "beta")
    displays = []
    snapshots = []
    for discovered in (order, tuple(reversed(order))):
        loaded = load(root)
        assert not loaded.errors
        loaded.history = History({identity: loaded.history.events[identity] for identity in discovered}, loaded.history.content)
        assert not any(finding.check == "C9d" for finding in check(loaded))
        snapshots.append(loaded)
        displays.append(review_cards(loaded, ["decision/reviewer"]))
    assert displays[0].cards[0].lines == displays[1].cards[0].lines
    assert displays[0].fingerprint == displays[1].fingerprint
    monkeypatch.setattr(receipts_module, "load_locked", lambda root: snapshots[1])
    with locked_review(root, ["decision/reviewer"], displays[0].fingerprint, by="owner"):
        pass


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_receipt_effect_fingerprint_includes_bound_delegation(tmp_path, layout):
    snapshot, event = reviewed_account()
    chosen = snapshot.history.reviewed_option(Record(event), snapshot.entries)
    assert map_at(event, "receipt", "effects")["decision/policy#three"] == fingerprint(record_data(chosen))
    changed: dict[str, Value] = {
        **record_data(chosen),
        "delegates": {"targets": ["area/shop"], "when": {"text": "Only reversible changes."}},
    }
    receipt = map_at(event, "receipt")
    map_at(receipt, "effects")["decision/policy#three"] = fingerprint(changed)
    receipt["meaning"] = receipt_meaning(receipt)
    snapshot.history = with_event(snapshot, event)
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    errors = load(root).errors
    assert any("effect differs from reviewed option" in error.text for error in errors), errors


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("change", ["missing-authority", "option-grant"])
def test_resealed_receipt_members_must_agree_with_retained_history(tmp_path, layout, change):
    snapshot, event = reviewed_account()
    receipt = map_at(event, "receipt")
    if change == "missing-authority":
        del map_at(receipt, "authority")["decision/other"]
    else:
        before = map_at(event, "before")
        old_ref = before["decision/policy"]
        assert isinstance(old_ref, str)
        policy = record_data(snapshot.history.content[old_ref])
        options = list_at(policy, "options")
        option = map_at(options[0])
        option["delegates"] = {"targets": ["area/shop"], "when": {"text": "Undisplayed delegation."}}
        ref = fingerprint(policy)
        before["decision/policy"] = map_at(event, "after")["decision/policy"] = ref
        snapshot.history = History(snapshot.history.events, {**snapshot.history.content, ref: Record(policy)})
    receipt["meaning"] = receipt_meaning(receipt)
    snapshot.history = with_event(snapshot, event)
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    errors = load(root).errors
    expected = {
        "missing-authority": "authority differs",
        "option-grant": "effect differs from reviewed option",
    }
    assert any(error.subject == "history" and expected[change] in error.text for error in errors), errors
    assert not any("receipt meaning mismatch" in error.text for error in errors)


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_nested_fill_hints_ignore_mapping_discovery_order(tmp_path, layout):
    snapshot = shop()
    snapshot.add(Record({"kind": "flow", "id": "launch", "area": "shop", "steps": []}))
    step: dict[str, Value] = {"id": "spawn", "who": {"fill": "actor"}, "waits": {"fill": "blocking"}}
    displays = []
    root = tmp_path / layout
    for fields in (step, dict(reversed(list(step.items())))):
        persist_snapshot(root, snapshot)
        loaded = load(root)
        assert not loaded.errors
        loaded.entries["decision/policy"].write(
            "options", [parse_fields({"id": "draft", "sets": {"flow/launch": {"steps": [fields]}}}, "Option")]
        )
        displays.append(review_cards(loaded, ["decision/policy"]))
    assert displays[0].cards[0].lines == displays[1].cards[0].lines
    assert displays[0].fingerprint == displays[1].fingerprint


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("identity", ["sets", "options"])
def test_displayed_grants_accept_all_valid_event_identities(tmp_path, layout, identity):
    snapshot = shop()
    grant: dict[str, Value] = {"targets": ["decision/policy"], "when": {"text": "Only reversible changes."}}
    snapshot.add(Record({"kind": "decision", "id": "grant", "area": "shop", "options": [{"id": "allow", "delegates": grant}]}))
    record_answer(snapshot, "decision/grant", "allow", identity=identity)
    event = record_data(record_answer(snapshot, "decision/policy", "three", identity="selected"))
    event.update(by="agent", delegated=identity)
    snapshot.history = with_event(snapshot, event)
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    loaded = load(root)
    assert not loaded.errors
    display = review_cards(loaded, ["decision/policy"])
    with locked_review(root, ["decision/policy"], display.fingerprint, by="agent", delegated=identity):
        pass


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_pending_create_preserves_absence_through_reload(tmp_path, layout):
    snapshot = shop()
    snapshot.entries["decision/policy"].write("options", [{"id": "new", "sets": {"parameter/new": {"area": "shop", "value": 3}}}])
    event = record_answer(snapshot, "decision/policy", "new", identity="pending", pending=True)
    assert event.child("receipt").child("targets").value("parameter/new") is None
    assert event.child("before").value("parameter/new") is None
    assert event.child("after").value("parameter/new") is None
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    loaded = load(root)
    assert not loaded.errors
    assert "parameter/new" not in effective_snapshot(loaded).entries
    assert not effective_answers(loaded)


def consequence_option(field: str) -> dict[str, Value]:
    consequences: dict[str, Value] = {
        "defers": ["decision/policy"],
        "delegates": {"targets": ["area/other"], "when": {"text": "Only reversible changes."}},
        "accepts": [
            {"call": "flow/worker#steps/work", "reviewed": {"id": "work"}, "obligations": [{"kind": "description", "result": "results"}]}
        ],
    }
    return {"id": "later", field: consequences[field]}


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("field", ["defers", "accepts", "delegates"])
def test_new_effective_decision_consequence_refuses_a_stale_review(tmp_path, layout, field):
    snapshot = shop()
    snapshot.add(Record({"kind": "area", "id": "shop", "area": "shop", "says": "Shop."}))
    snapshot.entries["decision/policy"].write("applies_to", ["decision/schedule"])
    snapshot.add(Record({"kind": "decision", "id": "schedule", "area": "shop", "options": [consequence_option(field)]}))
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    before = load(root)
    original = review_cards(before, ["decision/policy"])
    initial_labels = next(item.labels for item in computed_work(before, []).items if item.subject == "decision/policy#proposal/three")
    assert Status.WAITING in initial_labels and Status.PARKED not in initial_labels
    baseline = read_baseline(root)
    event = record_answer(before, "decision/schedule", "later", identity="scheduled")
    if field == "defers":
        content: dict[str, Value] = {ref: record_data(entry) for ref, entry in before.history.content.items()}
        imported = save_batch(root, baseline, {"members": [], "inspection": {}}, events={"scheduled": record_data(event)}, content=content)
        assert imported.can_save, imported.findings
    else:
        persist_snapshot(root, before)
    after = load(root)
    assert not after.errors
    if field == "defers":
        labels = next(item.labels for item in computed_work(after, []).items if item.subject == "decision/policy#proposal/three")
        assert Status.WAITING in labels and Status.PARKED in labels
    with (
        pytest.raises(ReceiptError, match="R2: review changed; display it again"),
        locked_review(root, ["decision/policy"], original.fingerprint, by="owner"),
    ):
        pytest.fail("new effective consequences must invalidate the old review")
    fresh = review_cards(after, ["decision/policy"])
    assert fresh.cards[0].lines != original.cards[0].lines
    assert map_at(build_receipt(fresh), "targets")["decision/schedule"] != map_at(build_receipt(original), "targets")["decision/schedule"]
    with locked_review(root, ["decision/policy"], fresh.fingerprint, by="owner"):
        pass


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("field", ["defers", "accepts", "delegates"])
def test_effective_decision_consequences_have_one_discovery_order(tmp_path, layout, field):
    snapshot = shop()
    snapshot.entries["decision/policy"].write("applies_to", ["decision/schedule"])
    snapshot.add(Record({"kind": "decision", "id": "schedule", "area": "shop", "options": [consequence_option(field)]}))
    for identity in ("alpha", "beta"):
        record_answer(snapshot, "decision/schedule", "later", identity=identity, synthetic=True)
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    snapshot = load(root)
    assert not snapshot.errors
    original = review_cards(snapshot, ["decision/policy"])
    history = snapshot.history
    snapshot.history = History(dict(reversed(list(history.events.items()))), history.content, history.baseline)
    reordered = review_cards(snapshot, ["decision/policy"])
    assert original.cards[0].lines == reordered.cards[0].lines
    assert original.fingerprint == reordered.fingerprint
    assert field in next(line for line in original.cards[0].lines if line.startswith("    decision/schedule:"))


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_locked_review_refuses_an_empty_answer_selection(tmp_path, layout):
    root = tmp_path / layout
    snapshot = write_shop(root)
    empty = review_cards(snapshot, [])
    with pytest.raises(ReceiptError, match="empty"), locked_review(root, [], empty.fingerprint, by="owner"):
        pytest.fail("an answer selection must contain a decision")


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("edit", ["activate", "displace"])
def test_answer_event_edits_cannot_change_grant_effects(tmp_path, layout, edit):
    """ogy-pky4 / ogy-8kxu: unchanged review evidence cannot authorize event edits."""
    snapshot = shop()
    grant: dict[str, Value] = {"targets": ["decision/policy"], "when": {"text": "Only reversible changes."}}
    snapshot.add(
        Record({"kind": "decision", "id": "grant", "area": "shop", "options": [{"id": "allow", "delegates": grant}, {"id": "stop"}]})
    )
    record_answer(snapshot, "decision/grant", "allow", identity="permission", pending=edit == "activate")
    identity = "permission"
    if edit == "displace":
        record_answer(snapshot, "decision/grant", "stop", identity="later", synthetic=True)
        identity = "later"
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    baseline = read_baseline(root)
    assert not baseline.snapshot.errors
    grants = map_at(build_receipt(review_cards(baseline.snapshot, ["decision/policy"])), "authority", "decision/policy", "grants")
    assert bool(grants) is (edit == "displace")
    event = record_data(snapshot.history.events[identity])
    original_receipt = event["receipt"]
    if edit == "activate":
        del event["condition"]
    else:
        map_at(event, "supersedes", 0)["fields"] = [["options", "allow", "delegates"]]
    assert event["receipt"] == original_receipt
    # Import into a fresh history, so immutable-event conflict cannot mask the gap.
    fresh = tmp_path / "import" / layout
    for address, entry in snapshot.entries.items():
        any_yaml.replace(fresh / f"{address}.yml", record_data(entry))
    events: dict[str, Value] = {key: record_data(value) for key, value in snapshot.history.events.items()}
    events[identity] = event
    content: dict[str, Value] = {key: record_data(value) for key, value in snapshot.history.content.items()}
    imported = save_batch(fresh, read_baseline(fresh), {"members": [], "inspection": {}}, events=events, content=content)
    assert not imported.can_save and any("answer binding mismatch" in f.text for f in imported.findings), imported.findings
    any_yaml.replace(root / "history/events" / f"{identity}.yml", event)
    assert any("answer binding mismatch" in error.text for error in load(root).errors)


@pytest.mark.parametrize("member", sorted((history_events.COMMON | history_events.SPECIFIC["answer"]) - {"binding"}))
def test_answer_binding_covers_every_declared_event_member(member):
    snapshot = shop()
    event = record_data(record_answer(snapshot, "decision/policy", "three"))
    sealed = event["binding"]
    assert answer_binding("reviewed", event) == sealed
    # Enumerate the decoder's schema, not a second list of projection fields.
    event[member] = {"edited": True}
    assert answer_binding("reviewed", event) != sealed, member


def test_future_answer_members_are_bound_without_changing_the_binding_rule(monkeypatch):
    snapshot = shop()
    event = record_data(record_answer(snapshot, "decision/policy", "three"))
    monkeypatch.setitem(history_events.SPECIFIC, "answer", history_events.SPECIFIC["answer"] | {"future_effect"})
    event["future_effect"] = {"nested": ["first"]}
    event = seal_answer("future", event)
    assert read_event("future", event).child("future_effect").strings("nested") == ["first"]
    map_at(event, "future_effect")["nested"] = ["second"]
    with pytest.raises(ValueError, match="answer binding mismatch"):
        read_event("future", event)


@pytest.mark.parametrize("binding", [None, "0" * 64])
def test_unsealed_answers_are_refused_instead_of_upgraded(binding):
    event = record_data(record_answer(shop(), "decision/policy", "three"))
    if binding is None:
        del event["binding"]
    else:
        event["binding"] = binding
    with pytest.raises(ValueError, match="answer binding mismatch"):
        read_event("old", event)


def test_answer_writer_seals_after_generating_the_instant():
    event = record_data(record_answer(shop(), "decision/policy", "three", pending=True))
    del event["at"]
    del event["binding"]
    identity, written = new_event(event)
    data = record_data(written)
    assert data["binding"] == answer_binding(identity, data)
    assert data["condition"] == "pending"
    assert read_event(identity, data) == written


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_swapped_answer_filenames_cannot_redirect_grant_supersession(tmp_path, layout):
    """A content-ordered grant and refusal keep their identities across load and import."""
    snapshot = granted_shop()
    grant = snapshot.entries["decision/grant"]
    grant.write("options", [*[record_data(option) for option in grant.options()], {"id": "stop"}])
    snapshot.history = History()
    for identity, option, says in (("permission", "allow", "First change."), ("second", "stop", "Second change.")):
        event = record_data(record_answer(snapshot, "decision/grant", option, identity=identity, synthetic=True))
        grant.write("says", says)
        ref = fingerprint(record_data(grant))
        map_at(event, "after")["decision/grant"] = ref
        event["supersedes"] = []
        snapshot.history = History(
            {**snapshot.history.events, identity: read_event(identity, seal_answer(identity, event))},
            {**snapshot.history.content, ref: Record(record_data(grant))},
        )
    event = record_data(record_answer(snapshot, "decision/grant", "stop", identity="revoked", synthetic=True))
    event["supersedes"] = [
        {"event": "permission", "target": "decision/grant", "fields": [["options", "allow", "delegates"]]},
        {"event": "second", "target": "decision/grant", "fields": [["says"]]},
    ]
    snapshot.history = History(
        {**snapshot.history.events, "revoked": read_event("revoked", seal_answer("revoked", event))}, snapshot.history.content
    )
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    loaded = load(root)
    assert not loaded.errors
    assert not map_at(build_receipt(review_cards(loaded, ["decision/policy"])), "authority", "decision/policy", "grants")
    events: dict[str, Value] = {key: record_data(value) for key, value in snapshot.history.events.items()}
    events["permission"], events["second"] = events["second"], events["permission"]
    fresh = tmp_path / "fresh" / layout
    for address, entry in snapshot.entries.items():
        any_yaml.replace(fresh / f"{address}.yml", record_data(entry))
    content: dict[str, Value] = {key: record_data(value) for key, value in snapshot.history.content.items()}
    imported = save_batch(fresh, read_baseline(fresh), {"members": [], "inspection": {}}, events=events, content=content)
    assert not imported.can_save and any("answer binding mismatch" in finding.text for finding in imported.findings)
    for key in ("permission", "second"):
        any_yaml.replace(root / "history/events" / f"{key}.yml", events[key])
    assert any("answer binding mismatch" in error.text for error in load(root).errors)


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("supplied", [Unresolved.UNKNOWN, FillValue("b")])
@pytest.mark.parametrize("source", ["writer", "direct"])
def test_typed_pending_answer_fills_roundtrip_durable_binding(tmp_path, layout, supplied, source):
    snapshot = shop()
    policy = snapshot.entries["decision/policy"]
    policy.write("options", [{"id": "choose", "sets": {"parameter/hold": {"value": {"fill": "duration"}}}}])
    root = tmp_path / layout
    for address, entry in snapshot.entries.items():
        any_yaml.replace(root / f"{address}.yml", record_data(entry))
    snapshot = load(root)
    event = record_data(record_answer(snapshot, "decision/policy", "choose", pending=True))
    map_at(event, "choice")["fills"] = {"duration": supplied}
    event["receipt"] = build_receipt(review_cards(snapshot, ["decision/policy"], fills={"decision/policy": {"duration": supplied}}))
    if source == "writer":
        identity, written = new_event(event)
        event = record_data(written)
    else:
        identity = "direct"
        event["binding"] = answer_binding(identity, event)
        assert map_at(event, "choice", "fills")["duration"] == supplied
    imported = save_batch(root, read_baseline(root), {"members": [], "inspection": {}}, events={identity: event})
    assert imported.can_save, imported.findings
    loaded = load(root)
    assert not loaded.errors
    assert loaded.history.events[identity].child("choice").value("fills") == literal_data({"duration": supplied})
