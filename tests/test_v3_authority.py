"""Owner grants and activation authority share one live rule (ogy-vdhc)."""

import json
from pathlib import Path

import pytest
from tests.test_v3_cli_review import files
from tests.test_v3_mutations import inspected
from tests.test_v3_receipts import granted_shop, persist_snapshot
from tests.v3_records import load_fixture, record_answer

from ogy.v3 import receipts
from ogy.v3 import review_cards as cards_module
from ogy.v3.answers import answer_batch
from ogy.v3.assignments import effective_answers
from ogy.v3.authority import authority
from ogy.v3.cli import run
from ogy.v3.history import History, validate_history
from ogy.v3.history_events import read_event, seal_answer
from ogy.v3.model import Record, Value, literal_data, record_data
from ogy.v3.receipts import ReceiptError, locked_review
from ogy.v3.review_cards import card_authority, review_cards
from ogy.v3.review_history import review_changes, reviewed_inputs
from ogy.v3.snapshot import load
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch


def command_answer(root, decision, option, *, by="owner", delegated=None, fills=None, meaning=None):
    supplied = {decision: fills} if fills else None
    display = review_cards(load(root), [decision], fills=supplied)
    arguments = ["answer", str(root), decision, option, "--seen", meaning or display.fingerprint, "--said", "Use this choice.", "--by", by]
    if delegated:
        arguments.extend(["--delegated", delegated])
    if fills:
        arguments.extend(["--fills", json.dumps(fills)])
    return run(arguments)


def command_put(root, batch):
    path = root.parent / "batch.json"
    path.write_text(json.dumps(literal_data(batch)), encoding="utf-8")
    assert run(["put", str(root), "--file", str(path)]) == 0


def area_grant(root, *, explicit=False, filled=False, answered=True):
    snapshot = granted_shop()
    snapshot.history = History()
    snapshot.add(Record({"kind": "area", "id": "work", "area": "work"}))
    snapshot.add(Record({"kind": "area", "id": "shop", "area": "shop"}))
    snapshot.entries["parameter/hold"].write("area", "work")
    grant = snapshot.entries["decision/grant"]
    grant.write("area", "work")
    targets: list[Value] = ["area/shop", *(["decision/policy"] if explicit else [])]
    option: dict[str, Value] = {"id": "allow", "delegates": {"targets": targets, "when": {"text": "Reversible only."}}}
    if filled:
        snapshot.add(Record({"kind": "parameter", "id": "unrelated", "area": "work", "value": 1}))
        option["sets"] = {"parameter/unrelated": {"value": {"fill": "duration"}}}
    sibling: list[Value] = [{"id": "other", "sets": {"parameter/unrelated": {"value": {"fill": "duration"}}}}] if filled else []
    grant.write("options", [option, *sibling])
    snapshot.add(Record({"kind": "decision", "id": "revoke", "area": "work", "options": [{"id": "stop", "sets": {"area/shop": None}}]}))
    persist_snapshot(root, snapshot)
    if not answered:
        return ""
    assert command_answer(root, "decision/grant", "allow", fills={"duration": 7} if filled else None) == 0
    return next(key for key, event in load(root).history.events.items() if event.text("operation") == "answer")


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("loss", ["remove", "withdraw"])
@pytest.mark.parametrize("prior_answer", [False, True])
def test_area_target_must_remain_live_for_review_and_activation(tmp_path, capsys, monkeypatch, *, layout, loss, prior_answer):
    """ogy-clfxq: Given a live area grant, removal revokes new choices but preserves receipts."""
    root = tmp_path / layout
    permission = area_grant(root)
    assert permission in card_authority(load(root), "decision/policy").child("grants").data
    if prior_answer:
        assert command_answer(root, "decision/policy", "three", by="agent", delegated=permission) == 0
    stale = review_cards(load(root), ["decision/policy"])
    if loss == "remove":
        assert command_answer(root, "decision/revoke", "stop") == 0
    else:
        command_put(root, inspected(load(root), "area/shop", "withdraw", {"reason": "Retire shop."}))
    capsys.readouterr()
    current = load(root)
    assert not current.errors
    assert "area/shop" not in current.entries
    assert sum(event.text("by") == "agent" and event.text("operation") == "answer" for event in current.history.events.values()) == int(
        prior_answer
    )
    fresh = review_cards(current, ["decision/policy"])
    before = files(root)
    for meaning, diagnostic in (
        (stale.fingerprint, "R2: review changed; display it again"),
        (fresh.fingerprint, "R3: missing displayed authority basis for decision/policy"),
    ):
        assert command_answer(root, "decision/policy", "three", by="agent", delegated=permission, meaning=meaning) == 3
        assert diagnostic in capsys.readouterr().out
        assert files(root) == before
    assert not card_authority(current, "decision/policy").child("grants").data
    monkeypatch.setattr(receipts, "review_cards", lambda *args, **kwargs: stale)
    with (
        pytest.raises(ReceiptError, match=f"R3: missing effective owner grant for decision/policy: {permission}"),
        locked_review(root, ["decision/policy"], stale.fingerprint, by="agent", delegated=permission),
    ):
        pytest.fail("removed area must not authorize activation")


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_explicit_decision_target_survives_area_removal(tmp_path, layout):
    """Given independent area and decision targets, losing one leaves the other usable."""
    root = tmp_path / layout
    permission = area_grant(root, explicit=True)
    assert command_answer(root, "decision/revoke", "stop") == 0
    assert permission in card_authority(load(root), "decision/policy").child("grants").data
    assert command_answer(root, "decision/policy", "three", by="agent", delegated=permission) == 0
    assert not load(root).errors


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize(
    "target,loss",
    [("decision/policy", "withdraw"), ("area/shop", "kind-changed"), ("area/shop", "retired-entry"), ("decision/grant", "retired-entry")],
)
def test_grant_covering_target_requires_current_entry_of_its_kind(tmp_path, layout, target, loss):
    """ogy-clfxq siblings: absent decision and wrong-kind area cannot cover a choice."""
    root = tmp_path / layout
    permission = area_grant(root, explicit=target.startswith("decision/"))
    snapshot = load(root)
    displayed = card_authority(snapshot, "decision/policy")
    if loss == "withdraw":
        command_put(root, inspected(snapshot, target, "withdraw", {"reason": "Retire policy."}))
        snapshot = load(root)
        # Isolate the explicit decision target after the independent area path disappears.
        command_put(root, inspected(snapshot, "area/shop", "withdraw", {"reason": "Retire independent area target."}))
        snapshot = load(root)
    elif loss == "retired-entry":
        retained = snapshot.entries[target]
        command_put(root, inspected(snapshot, target, "withdraw", {"reason": "Retire authority entry."}))
        snapshot = load(root)
        # An interrupted publication can leave a file after history records its retirement.
        snapshot.entries[target] = retained
    else:
        # Hostile in-memory input: an address must not authenticate an entry of another kind.
        snapshot.entries[target] = Record({"kind": "term", "id": "shop", "area": "work"})
    block = authority(
        "decision/policy",
        area="shop",
        live=True,
        answers=effective_answers(snapshot),
        events=snapshot.history.events,
        entries=snapshot.entries,
        unchanged_inputs=reviewed_inputs(snapshot),
    )
    assert permission not in block.child("grants").data
    with pytest.raises(ValueError, match=f"missing effective owner grant for decision/policy: {permission}"):
        authority(
            "decision/policy",
            area="shop",
            live=True,
            answers=effective_answers(snapshot),
            events=snapshot.history.events,
            entries=snapshot.entries,
            unchanged_inputs=reviewed_inputs(snapshot),
            displayed=displayed,
            event=Record({"by": "agent", "delegated": permission}),
        )


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_pending_area_removal_does_not_retire_live_grant(tmp_path, layout):
    """Given a pending removal account, the still-live area remains an owner grant target."""
    root = tmp_path / layout
    permission = area_grant(root)
    snapshot = load(root)
    event = record_data(record_answer(snapshot, "decision/revoke", "stop", identity="pending-removal", pending=True))
    after = event["after"]
    assert isinstance(after, dict)
    after["area/shop"] = None
    snapshot.history = History(
        {**snapshot.history.events, "pending-removal": read_event("pending-removal", seal_answer("pending-removal", event))},
        snapshot.history.content,
    )
    persist_snapshot(root, snapshot)
    assert not load(root).errors
    assert permission in card_authority(load(root), "decision/policy").child("grants").data
    assert command_answer(root, "decision/policy", "three", by="agent", delegated=permission) == 0


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_filled_grant_option_keeps_review_and_activation_authority(tmp_path, layout):
    """ogy-xbjqv: Given an unrelated filled effect, an unchanged owner grant still works."""
    root = tmp_path / layout
    permission = area_grant(root, filled=True)
    current = load(root)
    assert not current.errors
    assert current.entries["parameter/unrelated"].value("value") == 7
    assert permission in card_authority(current, "decision/policy").child("grants").data
    assert command_answer(root, "decision/policy", "three", by="agent", delegated=permission) == 0
    assert not load(root).errors


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("change", ["sets", "delegates", "targets", "fill-name"])
def test_filled_grant_rejects_later_option_changes(tmp_path, capsys, monkeypatch, layout, change):
    """Given a bound owner grant, changing its option or Grant revokes live authority."""
    root = tmp_path / layout
    permission = area_grant(root, filled=True)
    stale = review_cards(load(root), ["decision/policy"])
    assert permission in card_authority(load(root), "decision/policy").child("grants").data
    option = record_data(next(iter(load(root).entries["decision/grant"].options())))
    if change == "sets":
        option["sets"] = {"parameter/unrelated": {"value": 9}}
    elif change == "fill-name":
        option["sets"] = {"parameter/unrelated": {"value": {"fill": "other"}}}
    elif change == "targets":
        option["delegates"] = {"targets": ["area/shop", "decision/revoke"], "when": {"text": "Reversible only."}}
    else:
        option["delegates"] = {"targets": ["area/shop"], "when": {"text": "A different condition."}}
    sibling = record_data(load(root).entries["decision/grant"].options()[1])
    command_put(root, inspected(load(root), "decision/grant", "convert", {"options": [option, sibling]}, reason="Revise grant."))
    capsys.readouterr()
    current = load(root)
    assert not current.errors
    assert not card_authority(current, "decision/policy").child("grants").data
    fresh = review_cards(current, ["decision/policy"])
    before = files(root)
    for meaning, diagnostic in (
        (stale.fingerprint, "R2: review changed; display it again"),
        (fresh.fingerprint, "R3: missing displayed authority basis for decision/policy"),
    ):
        assert command_answer(root, "decision/policy", "three", by="agent", delegated=permission, meaning=meaning) == 3
        assert diagnostic in capsys.readouterr().out
        assert files(root) == before
    monkeypatch.setattr(receipts, "review_cards", lambda *args, **kwargs: stale)
    with (
        pytest.raises(ReceiptError, match=f"R3: missing effective owner grant for decision/policy: {permission}"),
        locked_review(root, ["decision/policy"], stale.fingerprint, by="agent", delegated=permission),
    ):
        pytest.fail("changed granting option must not authorize activation")


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_unchosen_fill_replacement_preserves_selected_grant(tmp_path, layout):
    """Given a literal selected grant, replacing an unchosen fill with its literal keeps authority."""
    root = tmp_path / layout
    snapshot = granted_shop()
    snapshot.history = History()
    grant = snapshot.entries["decision/grant"]
    chosen = record_data(grant.options()[0])
    sibling: dict[str, Value] = {"id": "other", "sets": {"parameter/hold": {"value": {"fill": "n"}}}}
    grant.write("options", [chosen, sibling])
    persist_snapshot(root, snapshot)
    assert command_answer(root, "decision/grant", "allow", fills={"n": 7}) == 0
    permission = next(iter(load(root).history.events))
    sibling["sets"] = {"parameter/hold": {"value": 7}}
    command_put(root, inspected(load(root), "decision/grant", "convert", {"options": [chosen, sibling]}, reason="Bind alternative."))
    assert permission in card_authority(load(root), "decision/policy").child("grants").data
    assert command_answer(root, "decision/policy", "three", by="agent", delegated=permission) == 0
    assert not load(root).errors


def conditional_grant(root, field, dependency="written"):
    snapshot = granted_shop()
    snapshot.history = History()
    snapshot.add(Record({"kind": "parameter", "id": "duration", "area": "shop", "value": 7, "unit": "hours"}))
    snapshot.add(Record({"kind": "parameter", "id": "unrelated", "area": "shop", "value": 1}))
    snapshot.entries["decision/grant"].write(
        "options",
        [
            {
                "id": "allow",
                "sets": {"parameter/duration": {field: {"fill": "duration"}}},
                "delegates": {
                    "targets": ["decision/policy"],
                    "when": {
                        "text": "Only select a report horizon no longer than parameter/duration as approved here.",
                        "uses": ["parameter/duration"],
                    },
                },
            }
        ],
    )
    if dependency != "written":
        option = record_data(snapshot.entries["decision/grant"].options()[0])
        option.pop("sets")
        if dependency == "decision":
            option["delegates"] = {"targets": ["decision/policy"], "when": {"text": "Respect the reviewed duration."}}
            snapshot.entries["decision/grant"].write("uses", ["parameter/duration"])
        snapshot.entries["decision/grant"].write("options", [option])
    snapshot.entries["decision/policy"].write(
        "options",
        [
            {"id": "week", "sets": {"parameter/hold": {"value": 7, "unit": "days"}}},
            {"id": "month", "sets": {"parameter/hold": {"value": 30, "unit": "days"}}},
        ],
    )
    if field == "value" or dependency != "written":
        snapshot.entries["parameter/duration"].write("unit", "days")
    persist_snapshot(root, snapshot)
    fills = {"duration": "days" if field == "unit" else 7} if dependency == "written" else None
    assert command_answer(root, "decision/grant", "allow", fills=fills) == 0
    return next(iter(load(root).history.events))


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("field,dependency", [("unit", "written"), ("value", "written"), ("unit", "condition"), ("unit", "decision")])
@pytest.mark.parametrize("prior_answer", [False, True])
def test_changed_reviewed_grant_input_revokes_display_and_activation(
    tmp_path, capsys, monkeypatch, *, layout, field, dependency, prior_answer
):
    """Given a reviewed condition, a changed amount or unit revokes new answers, preserving old receipts."""
    root = tmp_path / layout
    permission = conditional_grant(root, field, dependency)
    if prior_answer:
        assert command_answer(root, "decision/policy", "week", by="agent", delegated=permission) == 0
    stale = review_cards(load(root), ["decision/policy"])
    changed = "value" if field == "unit" else "unit"
    command_put(
        root,
        inspected(load(root), "parameter/duration", "patch", {changed: {"fill": "n"}}, fills={"n": 30 if changed == "value" else "years"}),
    )
    current = load(root)
    assert not current.errors
    assert f"parameter/duration changed since {permission}" in review_changes(current, "decision/grant")
    assert sum(event.text("by") == "agent" and event.text("operation") == "answer" for event in current.history.events.values()) == int(
        prior_answer
    )
    fresh = review_cards(current, ["decision/policy"])
    before = files(root)
    capsys.readouterr()
    for meaning, diagnostic in (
        (stale.fingerprint, "R2: review changed; display it again"),
        (fresh.fingerprint, "R3: missing displayed authority basis for decision/policy"),
    ):
        if prior_answer:
            continue  # CLI refuses a second answer before reaching authority validation.
        assert command_answer(root, "decision/policy", "month", by="agent", delegated=permission, meaning=meaning) == 3
        assert diagnostic in capsys.readouterr().out
        assert files(root) == before
    assert not card_authority(current, "decision/policy").child("grants").data
    monkeypatch.setattr(receipts, "review_cards", lambda *args, **kwargs: stale)
    with (
        pytest.raises(ReceiptError, match=f"R3: missing effective owner grant for decision/policy: {permission}"),
        locked_review(root, ["decision/policy"], stale.fingerprint, by="agent", delegated=permission),
    ):
        pytest.fail("changed reviewed inputs must not authorize activation")


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("field,dependency", [("unit", "written"), ("value", "written"), ("unit", "condition"), ("unit", "decision")])
@pytest.mark.parametrize("change_unrelated", [False, True])
def test_unchanged_reviewed_grant_inputs_keep_authority(tmp_path, layout, field, dependency, change_unrelated):
    root = tmp_path / layout
    permission = conditional_grant(root, field, dependency)
    if change_unrelated:
        command_put(root, inspected(load(root), "parameter/unrelated", "patch", {"value": 30}))
    assert permission in card_authority(load(root), "decision/policy").child("grants").data
    assert command_answer(root, "decision/policy", "week", by="agent", delegated=permission) == 0
    assert not load(root).errors


def retire_grant(root, loss):
    """Use real inspected writes and owner answers to retire a grant source."""
    # Establish ordinary history ordering before the answer-driven removal.
    baseline = read_baseline(root)
    result = save_batch(
        root, baseline, inspected(baseline.snapshot, "decision/grant", "convert", {"says": "Grant choices."}, reason="Clarify grant.")
    )
    assert result.can_save, result.findings
    if loss == "remove":
        display = review_cards(load(root), ["decision/revoke"])
        result = answer_batch(
            root,
            [{"decision": "decision/revoke", "option": "stop"}],
            display.fingerprint,
            by="owner",
            said="Remove the delegation decision.",
        )
    else:
        baseline = read_baseline(root)
        operation = "withdraw" if loss == "withdraw" else "convert"
        fields: Value = (
            {"reason": "Withdraw delegation."}
            if loss == "withdraw"
            else {
                "options": [
                    {"id": "stop"}
                    if loss == "option-removed"
                    else {
                        "id": "allow",
                        "delegates": {
                            "targets": ["decision/revoke"],
                            "when": {"text": "A different grant."},
                        },
                    },
                ]
            }
        )
        extra = {} if loss == "withdraw" else {"reason": "Retire grant."}
        result = save_batch(root, baseline, inspected(baseline.snapshot, "decision/grant", operation, fields, **extra))
    assert result.can_save, result.findings


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("loss", ["remove", "withdraw", "option-removed", "option-replaced"])
@pytest.mark.parametrize("prior_answer", [False, True])
def test_grant_source_must_remain_live_for_review_and_activation(tmp_path, monkeypatch, layout, loss, prior_answer):
    """Given an owner grant, losing its decision or chosen option revokes live eligibility."""
    snapshot = granted_shop()
    snapshot.add(
        Record({"kind": "decision", "id": "revoke", "area": "shop", "options": [{"id": "stop", "sets": {"decision/grant": None}}]})
    )
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    if prior_answer:
        display = review_cards(load(root), ["decision/policy"])
        result = answer_batch(
            root,
            [{"decision": "decision/policy", "option": "three"}],
            display.fingerprint,
            by="agent",
            delegated="permission",
            said="Use three days before revocation.",
        )
        assert result.can_save, result.findings
    stale = review_cards(load(root), ["decision/policy"])
    assert "permission" in card_authority(load(root), "decision/policy").child("grants").data
    retire_grant(root, loss)
    current = load(root)
    assert not current.errors
    assert (
        any(event.text("by") == "agent" and event.text("operation") == "answer" for event in current.history.events.values())
        == prior_answer
    )
    fresh = review_cards(current, ["decision/policy"])
    assert not card_authority(current, "decision/policy").child("grants").data
    before = files(root)
    for meaning, expected in (
        (stale.fingerprint, "R2: review changed; display it again"),
        (fresh.fingerprint, "R3: missing displayed authority basis for decision/policy"),
    ):
        result = answer_batch(
            root, [{"decision": "decision/policy", "option": "three"}], meaning, by="agent", delegated="permission", said="Use three days."
        )
        assert not result.can_save
        assert any(expected in finding.text for finding in result.findings)
        assert files(root) == before
    # Even a stale renderer cannot reintroduce a grant under the writer lock.
    monkeypatch.setattr(receipts, "review_cards", lambda *args, **kwargs: stale)
    with (
        pytest.raises(ReceiptError, match="missing effective owner grant for decision/policy: permission"),
        locked_review(root, ["decision/policy"], stale.fingerprint, by="agent", delegated="permission"),
    ):
        pytest.fail("lost source must not authorize activation")


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_owner_answered_target_displays_no_agent_grants(tmp_path, layout):
    snapshot = granted_shop()
    record_answer(snapshot, "decision/policy", "five", identity="owner-policy")
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    current = load(root)
    assert not current.errors
    assert not card_authority(current, "decision/policy").child("grants").data


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("by,delegated", [("agent", None), ("agent", "permission"), ("owner", "permission")])
def test_agent_or_delegated_grant_is_never_displayed(tmp_path, layout, by, delegated):
    """Given a synthetic agent grant, review must not misrepresent it as owner authority."""
    snapshot = granted_shop()
    event = record_data(snapshot.history.events["permission"])
    event.update(by=by, delegated=delegated)
    if delegated is None:
        del event["delegated"]
    # Deliberately hostile history: inspect the authority projection before decoder refusals.
    snapshot.history = History({"permission": Record(event)}, snapshot.history.content)
    persist_snapshot(tmp_path / layout, snapshot)
    block = card_authority(snapshot, "decision/policy")
    assert not block.child("grants").data, "only nondelegated owner answers confer authority"


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_revoked_grant_is_rechecked_live_even_with_stale_display(tmp_path, monkeypatch, layout):
    """Given a grant displayed before revocation, retained display membership cannot authorize activation."""
    snapshot = granted_shop()
    snapshot.entries["decision/grant"].write(
        "options",
        [
            *[record_data(option) for option in snapshot.entries["decision/grant"].options()],
            {"id": "stop"},
        ],
    )
    stale = review_cards(snapshot, ["decision/policy"])
    event = record_data(record_answer(snapshot, "decision/grant", "stop", identity="revoked", synthetic=True))
    event["supersedes"] = [{"event": "permission", "target": "decision/grant", "fields": [["options", "allow"]]}]
    snapshot.history = History(
        {**snapshot.history.events, "revoked": read_event("revoked", seal_answer("revoked", event))}, snapshot.history.content
    )
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    assert not load(root).errors
    monkeypatch.setattr(receipts, "review_cards", lambda *args, **kwargs: stale)
    with (
        pytest.raises(ReceiptError, match="missing effective owner grant for decision/policy: permission"),
        locked_review(root, ["decision/policy"], stale.fingerprint, by="agent", delegated="permission"),
    ):
        pytest.fail("stale displayed grants must not authorize activation")


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_t1_area_grant_excludes_added_decision_outside_targets(tmp_path, layout):
    snapshot = load_fixture(Path("evals/T1-capture/sol/entries"))
    snapshot.add(Record({"kind": "area", "id": "shop", "area": "shop"}))
    snapshot.add(
        Record(
            {
                "kind": "decision",
                "id": "grant",
                "area": "shop",
                "options": [
                    {"id": "allow", "delegates": {"targets": ["area/shop"], "when": {"text": "Reversible only."}}},
                ],
            }
        )
    )
    snapshot.add(Record({"kind": "decision", "id": "included", "area": "shop", "options": [{"id": "keep"}]}))
    record_answer(snapshot, "decision/grant", "allow", identity="permission")
    for identity, area in (("later", "shop"), ("added", "outside")):
        snapshot.add(Record({"kind": "decision", "id": identity, "area": area, "options": [{"id": "keep"}]}))
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    loaded = load(root)
    assert not loaded.errors
    assert "permission" in card_authority(loaded, "decision/included").child("grants").data
    assert not card_authority(loaded, "decision/later").child("grants").data
    assert not card_authority(loaded, "decision/added").child("grants").data
    assert not card_authority(loaded, "decision/grant").child("grants").data


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("target,fields", [("decision/policy", [["options", "five"]]), ("parameter/hold", [["value"]])])
def test_explicit_agent_supersession_cannot_displace_owner(tmp_path, layout, target, fields):
    """Given retained owner policy, agent supersedes fields cannot erase its assent."""
    snapshot = granted_shop()
    record_answer(snapshot, "decision/policy", "five", identity="owner-policy")
    event = record_data(record_answer(snapshot, "decision/policy", "three", identity="agent-policy", synthetic=True))
    event.update(by="agent", delegated="permission")
    event["supersedes"] = [{"event": "owner-policy", "target": target, "fields": fields}]
    snapshot.history = History(
        {**snapshot.history.events, "agent-policy": read_event("agent-policy", seal_answer("agent-policy", event))},
        snapshot.history.content,
    )
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    with pytest.raises(ValueError, match="agent answers cannot replace owner answer: owner-policy"):
        validate_history(snapshot.history, snapshot.entries)
    assert any("agent answers cannot replace owner answer: owner-policy" in error.text for error in load(root).errors)


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_owner_authority_can_replace_agent_and_cannot_use_its_own_grant(tmp_path, layout):
    snapshot = granted_shop()
    event = record_data(record_answer(snapshot, "decision/policy", "three", identity="agent-policy"))
    event.update(by="agent", delegated="permission")
    snapshot.history = History(
        {**snapshot.history.events, "agent-policy": read_event("agent-policy", seal_answer("agent-policy", event))},
        snapshot.history.content,
    )
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    snapshot = load(root)
    assert not snapshot.errors
    authority(
        "decision/policy",
        live=True,
        events=snapshot.history.events,
        answers=effective_answers(snapshot),
        event=Record({"by": "owner"}),
        entries=snapshot.entries,
        unchanged_inputs=reviewed_inputs(snapshot),
    )
    assert not card_authority(snapshot, "decision/grant").child("grants").data


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_answer_batch_cannot_create_its_own_authority(tmp_path, layout):
    snapshot = granted_shop()
    snapshot.history = History()
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    before = {path: path.read_bytes() for path in root.rglob("*.yml")}
    display = review_cards(load(root), ["decision/grant", "decision/policy"])
    result = answer_batch(
        root,
        [
            {"decision": "decision/grant", "option": "allow"},
            {"decision": "decision/policy", "option": "three"},
        ],
        display.fingerprint,
        by="agent",
        delegated="permission",
        said="Choose both.",
    )
    assert not result.can_save
    assert any("missing displayed authority basis for decision/grant" in finding.text for finding in result.findings)
    assert {path: path.read_bytes() for path in root.rglob("*.yml")} == before


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("arrival", ["new", "move"])
def test_area_grant_freezes_members_and_allows_original_answers(tmp_path, capsys, monkeypatch, layout, arrival):
    """ogy-31e11: Given T1 membership, later arrivals require renewed owner approval."""
    root = tmp_path / layout
    permission = area_grant(root)
    assert command_answer(root, "decision/policy", "three", by="agent", delegated=permission) == 0
    newcomer = "decision/later"
    fields = {"area": "work" if arrival == "move" else "shop", "options": [{"id": "keep"}]}
    command_put(root, {"members": [{"address": newcomer, "create": fields}], "inspection": {"absent": [newcomer]}})
    stale = review_cards(load(root), [newcomer])
    if arrival == "move":
        command_put(root, inspected(load(root), newcomer, "move", {"area": "shop"}))
    else:
        command_put(root, inspected(load(root), newcomer, "patch", {"says": "A later choice."}))
    fresh = review_cards(load(root), [newcomer])
    assert stale.fingerprint != fresh.fingerprint
    assert permission not in card_authority(load(root), newcomer).child("grants").data
    before = files(root)
    capsys.readouterr()
    missing = "R3: missing displayed authority basis for decision/later; area membership not retained at grant time"
    for meaning, diagnostic in (
        (stale.fingerprint, "R2: review changed; display it again"),
        (fresh.fingerprint, missing),
    ):
        assert command_answer(root, newcomer, "keep", by="agent", delegated=permission, meaning=meaning) == 3
        assert diagnostic in capsys.readouterr().out
        assert files(root) == before
    assert not load(root).errors
    # A renderer advertising expanded membership cannot authorize activation.
    advertised = load(root)
    account = record_data(advertised.history.events[permission])
    account["area_members"] = {"area/shop": ["decision/later", "decision/policy"]}
    advertised.history = History(
        {**advertised.history.events, permission: read_event(permission, seal_answer(permission, account))}, advertised.history.content
    )
    advertised.effective_view = None
    display = review_cards(advertised, [newcomer])
    monkeypatch.setattr(receipts, "review_cards", lambda *args, **kwargs: display)
    diagnostic = f"missing effective owner grant for decision/later: {permission}; area membership not retained at grant time"
    with (
        pytest.raises(ReceiptError, match=diagnostic),
        locked_review(root, [newcomer], display.fingerprint, by="agent", delegated=permission),
    ):
        pytest.fail("a displayed grant cannot expand its sealed boundary")


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("explicit", [False, True])
def test_area_grant_intersects_retained_and_current_membership(tmp_path, layout, explicit):
    root = tmp_path / layout
    permission = area_grant(root, explicit=explicit)
    command_put(root, inspected(load(root), "decision/policy", "move", {"area": "work"}))
    assert (permission in card_authority(load(root), "decision/policy").child("grants").data) == explicit
    assert command_answer(root, "decision/policy", "three", by="agent", delegated=permission) == (0 if explicit else 3)
    assert not load(root).errors


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_reviewed_area_renewal_covers_new_members(tmp_path, capsys, layout):
    """ogy-31e11: A reviewed owner switch renews membership through the real CLI."""
    root = tmp_path / layout
    area_grant(root, answered=False)
    snapshot = load(root)
    grant = snapshot.entries["decision/grant"]
    option = record_data(grant.options()[0])
    grant.write("options", [option, {**option, "id": "renew"}])
    persist_snapshot(root, snapshot)
    assert command_answer(root, "decision/grant", "allow") == 0
    permission = next(answer.id for answer in effective_answers(load(root)) if answer.decision == "decision/grant")
    command_put(
        root,
        {
            "members": [{"address": "decision/later", "create": {"area": "shop", "options": [{"id": "keep"}]}}],
            "inspection": {"absent": ["decision/later"]},
        },
    )
    assert permission not in card_authority(load(root), "decision/later").child("grants").data
    capsys.readouterr()
    assert run(["review", str(root), "--cards", "decision/grant"]) == 0
    output = capsys.readouterr().out
    display = review_cards(load(root), ["decision/grant"])
    assert display.fingerprint in output
    assert "Area grant renew area/shop decisions: decision/later, decision/policy" in output
    assert f"Displaces {permission} option allow:" in output
    assert command_answer(root, "decision/grant", "renew", meaning=display.fingerprint) == 0
    current = load(root)
    assert not current.errors
    renewed = next(answer.id for answer in effective_answers(current) if answer.decision == "decision/grant")
    assert renewed != permission
    assert current.history.events[renewed].child("area_members").strings("area/shop") == ["decision/later", "decision/policy"]
    for decision in ("decision/later", "decision/policy"):
        grants = card_authority(current, decision).child("grants").data
        assert renewed in grants
        assert permission not in grants
    assert command_answer(root, "decision/later", "keep", by="agent", delegated=renewed) == 0
    assert not load(root).errors


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("damage", ["unsealed", "not-list", "unknown", "wrong-kind", "other-area"])
def test_area_membership_is_sealed_and_history_validated(tmp_path, layout, damage):
    root = tmp_path / layout
    permission = area_grant(root)
    snapshot = load(root)
    event = record_data(snapshot.history.events[permission])
    assert event["area_members"] == {"area/shop": ["decision/policy"]}
    event["area_members"] = {
        "area/shop": "decision/policy"
        if damage == "not-list"
        else ["parameter/hold" if damage == "wrong-kind" else "decision/revoke" if damage == "other-area" else "decision/unknown"]
    }
    if damage == "unsealed":
        with pytest.raises(ValueError, match="answer binding mismatch"):
            read_event(permission, event)
        return
    # Resealing cannot make malformed or dangling membership valid history.
    try:
        changed = read_event(permission, seal_answer(permission, event))
        snapshot.history = History({**snapshot.history.events, permission: changed}, snapshot.history.content)
        persist_snapshot(root, snapshot)
        assert any("invalid area grant membership" in error.text for error in load(root).errors)
        assert run(["check", str(root)]) != 0
    except ValueError as error:
        assert "invalid area grant membership" in str(error)


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_legacy_area_grant_requires_recorded_membership(tmp_path, capsys, layout):
    root = tmp_path / layout
    permission = area_grant(root)
    snapshot = load(root)
    event = record_data(snapshot.history.events[permission])
    event.pop("area_members", None)
    snapshot.history = History({permission: read_event(permission, seal_answer(permission, event))}, snapshot.history.content)
    persist_snapshot(root, snapshot)
    assert not load(root).errors
    assert not card_authority(load(root), "decision/policy").child("grants").data
    assert command_answer(root, "decision/policy", "three", by="agent", delegated=permission) == 3
    assert "area membership not retained at grant time" in capsys.readouterr().out


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_area_membership_is_captured_once_and_removed_member_stays_readable(tmp_path, monkeypatch, layout):
    seed = granted_shop()
    monkeypatch.setattr(f"{__name__}.granted_shop", lambda: seed)
    capture = cards_module.grant_members
    calls = []

    def counted(snapshot, options):
        if any(option.child("delegates").strings("targets") for option in options):
            calls.append("grant review")
        return capture(snapshot, options)

    monkeypatch.setattr(cards_module, "grant_members", counted)
    root = tmp_path / layout
    area_grant(root)
    assert calls == ["grant review", "grant review"]  # Initial review, then lock-held re-render; writer reuses it.
    current = load(root)
    card_authority(current, "decision/policy")
    review_cards(current, ["decision/policy"])
    assert calls == ["grant review", "grant review"]
    command_put(root, inspected(current, "decision/policy", "withdraw", {"reason": "Retire policy."}))
    current = load(root)
    assert not current.errors
    assert (
        not authority(
            "decision/policy",
            area="shop",
            live=True,
            answers=effective_answers(current),
            events=current.history.events,
            entries=current.entries,
            unchanged_inputs=reviewed_inputs(current),
        )
        .child("grants")
        .data
    )
