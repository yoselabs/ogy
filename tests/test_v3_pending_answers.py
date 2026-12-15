"""Conditional accounts wait without changing policy; clarification appends assent (ogy-ihzq)."""

import pytest
from tests import test_v3_capture as capture
from tests.test_v3_answer_creation import CREATED, FRESH
from tests.test_v3_answers import files
from tests.test_v3_mutations import inspected
from tests.test_v3_receipts import granted_shop, persist_snapshot, shop

from ogy.v3 import answers
from ogy.v3.answers import answer_batch
from ogy.v3.assignments import effective_answers, pending_answers, prescriptions
from ogy.v3.checks import check
from ogy.v3.cli import run
from ogy.v3.find import search
from ogy.v3.model import Record, Value, record_data
from ogy.v3.review_cards import review_cards
from ogy.v3.review_history import recorded_choices
from ogy.v3.show_readback import readback_view
from ogy.v3.snapshot import base_path, load
from ogy.v3.storage import read_baseline
from ogy.v3.work import computed_work
from ogy.v3.writer import save_batch

LAYOUTS = pytest.mark.parametrize("layout", ["entries", "facts"])
captured_shop = capture.captured_shop


def choose(root, option="three", *, pending=False, note=None, seen=None, by="owner", delegated=None, decision="decision/policy"):
    choice = {"decision": decision, "option": option, "condition": "pending" if pending else "effective"}
    if note is not None:
        choice["note"] = note
    return answer_batch(
        root,
        [choice],
        seen or review_cards(load(root), [decision]).fingerprint,
        said="Use the selected policy.",
        by=by,
        delegated=delegated,
    )


def pending_id(root):
    return pending_answers(load(root))[0].id


def assert_saved(result):
    assert result.can_save, result.findings
    assert result.snapshot is not None
    assert not result.snapshot.errors


@LAYOUTS
@pytest.mark.parametrize("clarification", ["three", "five"])
def test_first_pending_then_unconditional_closes_immutable_account(tmp_path, layout, clarification):
    root = tmp_path / layout
    snapshot = shop()
    snapshot.entries["decision/policy"].write("proposal", {"chose": "five", "why": "Keep the longer holding period."})
    persist_snapshot(root, snapshot)
    stale = review_cards(load(root), ["decision/policy"]).fingerprint
    assert_saved(choose(root, pending=True, note="Reminders must work first."))
    identity = pending_id(root)
    snapshot = load(root)
    original = record_data(snapshot.history.events[identity])
    assert original["before"] == original["after"]
    assert not effective_answers(snapshot)
    assert not prescriptions(snapshot)
    assert snapshot.entries["parameter/hold"].value("value") == 5
    waiting = computed_work(snapshot, check(snapshot)).waiting
    assert any(item.subject == f"decision/policy#pending/{identity}" for item in waiting)
    assert any("#proposal/" in item.subject for item in waiting)
    rendered = review_cards(snapshot, ["decision/policy"]).render()
    for text in (identity, "Reminders must work first.", "Use the selected policy.", "Closes pending"):
        assert text in rendered
    assert "[pending]" in readback_view(snapshot)
    assert "pending" in search(snapshot, (identity,))[0].detail
    before = files(root)
    result = choose(root, clarification, seen=stale)
    assert not result.can_save
    assert any(f.check == "R2" for f in result.findings)
    assert files(root) == before
    assert_saved(choose(root, clarification))
    snapshot = load(root)
    assert not pending_answers(snapshot)
    assert len(effective_answers(snapshot)) == 1
    assert snapshot.entries["parameter/hold"].value("value") == (3 if clarification == "three" else 5)
    assert record_data(snapshot.history.events[identity]) == original
    assert not any("#pending/" in item.subject for item in computed_work(snapshot, check(snapshot)).items)
    closed = next(
        Record(item) for item in recorded_choices(snapshot, ("decision/policy",)) if isinstance(item, dict) and item.get("id") == identity
    )
    assert closed.text("status") == "superseded"
    assert closed.text("condition") == "pending"
    assert "not effective" in search(snapshot, (identity,))[0].detail
    assert "[not effective]" in readback_view(snapshot)
    assert "condition: pending" in readback_view(snapshot)
    assert "Reminders must work first." in readback_view(snapshot)


@LAYOUTS
def test_five_pending_three_three_five_never_resurrects_closed_pending(tmp_path, layout):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    retained = {}
    for option, pending, value in (("five", False, 5), ("three", True, 5), ("three", False, 3), ("five", False, 5)):
        assert_saved(choose(root, option, pending=pending))
        snapshot = load(root)
        assert snapshot.entries["parameter/hold"].value("value") == value
        for key, event in retained.items():
            assert record_data(snapshot.history.events[key]) == event
        retained = {key: record_data(event) for key, event in snapshot.history.events.items()}
        assert bool(pending_answers(snapshot)) == pending
    assert not any("#pending/" in item.subject for item in computed_work(snapshot, check(snapshot)).items)


@LAYOUTS
@pytest.mark.parametrize("option", ["three", "five"])
def test_second_pending_including_correction_is_named_and_atomic(tmp_path, layout, option):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    assert_saved(choose(root, pending=True))
    identity = pending_id(root)
    before = files(root)
    result = choose(root, option, pending=True)
    assert not result.can_save
    assert any(f"pending answer already exists: decision/policy {identity}" in f.text for f in result.findings)
    assert files(root) == before


@LAYOUTS
def test_a_pending_same_option_answer_is_refused(tmp_path, layout):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    assert_saved(choose(root, "five"))
    before = files(root)
    result = choose(root, "five", pending=True)
    assert not result.can_save
    assert any("same option" in f.text for f in result.findings)
    assert files(root) == before


@LAYOUTS
def test_a_delegated_same_option_answer_is_refused(tmp_path, layout):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    assert_saved(choose(root, "five"))
    before = files(root)
    result = choose(root, "five", by="agent", delegated="decision/policy")
    assert not result.can_save
    assert any("cannot replace owner answer" in f.text for f in result.findings)  # R3 refuses it before any confirmation
    assert files(root) == before


@LAYOUTS
def test_owner_confirmation_while_a_pending_answer_exists_keeps_it_pending(tmp_path, layout):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    assert_saved(choose(root, "five"))
    assert_saved(choose(root, pending=True))
    assert_saved(choose(root, "five"))
    assert [a.decision for a in effective_answers(load(root))] == ["decision/policy"]
    assert [a.decision for a in pending_answers(load(root))] == ["decision/policy"]  # the confirmation did not close it


@LAYOUTS
@pytest.mark.parametrize("pending", [False, True])
def test_displayed_no_effect_rejection_and_note_alone(tmp_path, layout, pending):
    root = tmp_path / layout
    snapshot = shop()
    snapshot.entries["decision/policy"].write("options", [{"id": "three", "sets": {"parameter/hold": {"value": 3}}}, {"id": "no"}])
    persist_snapshot(root, snapshot)
    if pending:
        assert_saved(choose(root, pending=True))
    assert_saved(choose(root, "no", note="The owner hesitated."))
    snapshot = load(root)
    assert snapshot.entries["parameter/hold"].value("value") == 5
    assert not pending_answers(snapshot)
    assert effective_answers(snapshot)[0].option.text("id") == "no"
    assert "The owner hesitated." in readback_view(snapshot)


@LAYOUTS
@pytest.mark.parametrize("effect", ["create", "field-null", "target-null"])
def test_pending_effects_neither_apply_nor_reserve_until_activation(tmp_path, layout, effect):
    root = tmp_path / layout
    snapshot = shop()
    target = FRESH if effect == "create" else "parameter/hold"
    patch = CREATED if effect == "create" else {"unit": None} if effect == "field-null" else None
    snapshot.entries["decision/policy"].write("options", [{"id": "choose", "sets": {target: patch}}])
    persist_snapshot(root, snapshot)
    literal = {key: record_data(entry) for key, entry in load(root).entries.items()}
    assert_saved(choose(root, "choose", pending=True))
    snapshot = load(root)
    assert {key: record_data(entry) for key, entry in snapshot.entries.items()} == literal
    assert not snapshot.reserved_ids
    assert not snapshot.reserved_parts
    event = snapshot.history.events[pending_id(root)]
    assert event.value("before") == event.value("after")
    if effect == "create":
        assert event.child("before").value(target) is None
        assert event.child("receipt").child("targets").value(target) is None
    assert_saved(choose(root, "choose"))
    snapshot = load(root)
    assert not pending_answers(snapshot)
    if effect == "create":
        assert target in snapshot.entries
    elif effect == "field-null":
        assert not snapshot.entries[target].has("unit")
    else:
        assert target not in snapshot.entries
        assert "hold" in snapshot.reserved_ids


@LAYOUTS
def test_independent_inspected_put_stales_old_review_and_survives_fresh_clarification(tmp_path, layout):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    assert_saved(choose(root, "five"))
    assert_saved(choose(root, pending=True))
    stale = review_cards(load(root), ["decision/policy"]).fingerprint
    baseline = read_baseline(root)
    assert_saved(save_batch(root, baseline, inspected(baseline.snapshot, "parameter/hold", "patch", {"says": "Independent description."})))
    before = files(root)
    result = choose(root, seen=stale)
    assert not result.can_save
    assert any(f.check == "R2" for f in result.findings)
    assert files(root) == before
    assert_saved(choose(root))
    assert load(root).entries["parameter/hold"].text("says") == "Independent description."


@LAYOUTS
@pytest.mark.parametrize("invalid", [False, True])
def test_mixed_effective_and_pending_batch_is_atomic(tmp_path, layout, invalid):
    root = tmp_path / layout
    snapshot = shop()
    snapshot.add(Record({"kind": "decision", "id": "other", "area": "shop", "options": [{"id": "keep"}]}))
    persist_snapshot(root, snapshot)
    display = review_cards(load(root), ["decision/policy", "decision/other"])
    before = files(root)
    result = answer_batch(
        root,
        [
            {"decision": "decision/policy", "option": "three", "condition": "pending"},
            {"decision": "decision/other", "option": "missing" if invalid else "keep"},
        ],
        display.fingerprint,
        said="Use both choices.",
        by="owner",
    )
    if invalid:
        assert not result.can_save
        assert files(root) == before
    else:
        assert_saved(result)
        snapshot = load(root)
        assert len(effective_answers(snapshot)) == len(pending_answers(snapshot)) == 1
        assert snapshot.entries["parameter/hold"].value("value") == 5


@LAYOUTS
@pytest.mark.parametrize("authority", ["grant", "absent", "owner"])
def test_pending_agent_uses_existing_authority(tmp_path, layout, authority):
    root = tmp_path / layout
    persist_snapshot(root, granted_shop() if authority != "absent" else shop())
    if authority == "owner":
        assert_saved(choose(root, "five"))
    before = files(root)
    result = choose(root, pending=True, by="agent", delegated="permission" if authority != "absent" else None)
    if authority == "grant":
        assert_saved(result)
        assert load(root).history.events[pending_id(root)].text("delegated") == "permission"
    else:
        assert not result.can_save
        assert files(root) == before


@LAYOUTS
@pytest.mark.parametrize("envelope", [False, True])
def test_pending_only_save_preserves_every_non_history_byte(tmp_path, layout, envelope):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    path = root / "parameter/hold.yml"
    path.write_text("# Keep this comment and order.\nunit: days\nvalue: 5\narea: shop\nid: hold\nkind: parameter\n")
    if envelope:
        base_path(root).write_text("# Keep the envelope.\nconstitution: area/constitution\nformat: ogy-v3\n")
    before = files(tmp_path)
    assert_saved(choose(root, pending=True))
    after = {key: data for key, data in files(tmp_path).items() if "/history/" not in key}
    assert after == before


@LAYOUTS
@pytest.mark.parametrize("tamper", ["missing", "extra", "misdirected", "fields"])
def test_clarification_requires_exact_disclosed_edge_set(tmp_path, monkeypatch, layout, tamper):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    assert_saved(choose(root, pending=True))
    original = answers.answer_data

    def altered(*args, **kwargs):
        data, retained = original(*args, **kwargs)
        edges = data["supersedes"]
        assert isinstance(edges, list) and edges
        if tamper == "missing":
            data["supersedes"] = []
        elif tamper == "extra":
            data["supersedes"] = [*edges, edges[0]]
        else:
            assert isinstance(edges[0], dict)
            edges[0]["target" if tamper == "misdirected" else "fields"] = "parameter/hold" if tamper == "misdirected" else []
        return data, retained

    monkeypatch.setattr(answers, "answer_data", altered)
    before = files(root)
    result = choose(root)
    assert not result.can_save
    assert files(root) == before


@LAYOUTS
def test_cli_pending_note_and_file_exclusion(tmp_path, capsys, layout):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    seen = review_cards(load(root), ["decision/policy"]).fingerprint
    args = ["answer", str(root), "--seen", seen, "--said", "Three days if reminders work.", "--by", "owner"]
    for flag in (["--pending"], ["--note", "Hesitant."]):
        before = files(root)
        with pytest.raises(SystemExit) as error:
            run([*args, "--file", str(tmp_path / "unused.yml"), *flag])
        assert error.value.code == 2
        assert files(root) == before
    assert run([*args, "decision/policy", "three", "--pending", "--note", "Reminders first."]) == 0
    snapshot = load(root)
    assert snapshot.entries["parameter/hold"].value("value") == 5
    assert "Reminders first." in readback_view(snapshot)
    assert "answers saved atomically" in capsys.readouterr().out


@LAYOUTS
@pytest.mark.parametrize("members", [{"condition": "maybe"}, {"condition": None}, {"note": " "}, {"note": 3}])
def test_condition_and_note_are_explicit_validated_members(tmp_path, layout, members):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    before = files(root)
    result = answer_batch(
        root,
        [{"decision": "decision/policy", "option": "three", **members}],
        review_cards(load(root), ["decision/policy"]).fingerprint,
        said="Choose three.",
        by="owner",
    )
    assert not result.can_save
    assert files(root) == before


@LAYOUTS
def test_independent_pending_accounts_survive_another_decision_clarification(tmp_path, layout):
    root = tmp_path / layout
    snapshot = shop()
    snapshot.add(Record({"kind": "decision", "id": "other", "area": "shop", "options": [{"id": "keep"}]}))
    persist_snapshot(root, snapshot)
    assert_saved(choose(root, pending=True))
    first = pending_id(root)
    assert_saved(choose(root, "keep", pending=True, decision="decision/other"))
    other = next(a.id for a in pending_answers(load(root)) if a.decision == "decision/other")
    assert_saved(choose(root))
    snapshot = load(root)
    assert {a.id for a in pending_answers(snapshot)} == {other}
    waiting = {item.subject for item in computed_work(snapshot, check(snapshot)).waiting}
    assert f"decision/other#pending/{other}" in waiting
    assert f"decision/policy#pending/{first}" not in waiting
    assert "not effective" in search(snapshot, (first,))[0].detail
    assert "pending" in search(snapshot, (other,))[0].detail


@LAYOUTS
def test_pending_fill_can_wait_but_effective_choice_requires_resolution(tmp_path, layout):
    root = tmp_path / layout
    snapshot = shop()
    snapshot.entries["decision/policy"].write("options", [{"id": "three", "sets": {"parameter/hold": {"value": {"fill": "duration"}}}}])
    persist_snapshot(root, snapshot)
    assert_saved(choose(root, pending=True))
    before = files(root)
    result = choose(root)
    assert not result.can_save
    assert any("fully resolved" in finding.text for finding in result.findings)
    assert files(root) == before
    fills: dict[str, Value] = {"duration": 3}
    display = review_cards(load(root), ["decision/policy"], fills={"decision/policy": fills})
    assert_saved(
        answer_batch(
            root,
            [{"decision": "decision/policy", "option": "three", "fills": fills}],
            display.fingerprint,
            said="Use three days unconditionally.",
            by="owner",
        )
    )
    assert load(root).entries["parameter/hold"].value("value") == 3
    assert not pending_answers(load(root))


def test_fresh_shop_cli_conditional_answer_and_unconditional_clarification(captured_shop):
    root, command = captured_shop
    for option, pending, value in (("long", False, 5), ("short", True, 5), ("short", False, 3), ("long", False, 5)):
        seen = capture.displayed_fingerprint(command("review", str(root), "--cards", "decision/hold-policy"))
        flags = ["--pending", "--note", "Reminders must work first."] if pending else []
        command(
            "answer",
            str(root),
            "decision/hold-policy",
            option,
            "--seen",
            seen,
            "--by",
            "owner",
            "--said",
            "Use this holding period subject to the displayed condition.",
            *flags,
        )
        assert f"value: {value}" in command("show", "parameter/hold", str(root))
    readback = command("show", "--view", "readback", str(root))
    assert "Recorded: 4 answers, 1 with a note, 0 by the agent" in readback
    assert "condition: pending (superseded)" in readback
    assert "Reminders must work first." in readback
    assert "#pending/" not in command("check", str(root))
