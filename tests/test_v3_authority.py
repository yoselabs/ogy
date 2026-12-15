"""Owner grants and activation authority share one live rule (ogy-vdhc)."""

from pathlib import Path

import pytest
from tests.test_v3_answers import files
from tests.test_v3_mutations import inspected
from tests.test_v3_receipts import granted_shop, persist_snapshot
from tests.v3_records import load_fixture, record_answer

from ogy.v3 import receipts
from ogy.v3.answers import answer_batch
from ogy.v3.assignments import effective_answers
from ogy.v3.authority import authority
from ogy.v3.history import History, validate_history
from ogy.v3.history_events import read_event, seal_answer
from ogy.v3.model import Record, Value, record_data
from ogy.v3.receipts import ReceiptError, locked_review
from ogy.v3.review_cards import card_authority, review_cards
from ogy.v3.snapshot import load
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch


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
    record_answer(snapshot, "decision/grant", "allow", identity="permission")
    for identity, area in (("included", "shop"), ("added", "outside")):
        snapshot.add(Record({"kind": "decision", "id": identity, "area": area, "options": [{"id": "keep"}]}))
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    loaded = load(root)
    assert not loaded.errors
    assert "permission" in card_authority(loaded, "decision/included").child("grants").data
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
        "decision/policy", live=True, events=snapshot.history.events, answers=effective_answers(snapshot), event=Record({"by": "owner"})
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
