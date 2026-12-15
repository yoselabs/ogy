"""The one answer command accepts explicit choices and refuses ambiguous assent."""

import json

import pytest
from tests.test_v3_answers import files
from tests.test_v3_receipts import granted_shop, persist_snapshot, shop
from tests.test_v3_review_cards import delegate
from tests.v3_records import record_answer

from ogy.v3.assignments import effective_answers
from ogy.v3.cli import run
from ogy.v3.history import History
from ogy.v3.model import Record
from ogy.v3.review_cards import review_cards
from ogy.v3.snapshot import load
lazy from ogy.v3.model import Value


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("refusal", ["self-grant", "owner-replacement"])
def test_agent_authority_refusals_are_specific_and_read_only(tmp_path, capsys, layout, refusal):
    """Given an owner grant, an agent cannot mint grants or replace the owner's policy."""
    snapshot = granted_shop()
    if refusal == "self-grant":
        snapshot.entries["decision/policy"].write(
            "options", [{"id": "three", "delegates": {"targets": ["area/shop"], "when": {"text": "Reversible only."}}}]
        )
        expected = "agent answers cannot grant authority: decision/policy"
    else:
        record_answer(snapshot, "decision/policy", "five", identity="owner-policy")
        expected = "agent answers cannot replace owner answer: owner-policy"
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    display = review_cards(load(root), ["decision/policy"])
    before = files(root)
    assert (
        run(
            [
                "answer",
                str(root),
                "decision/policy",
                "three",
                "--seen",
                display.fingerprint,
                "--said",
                "Use this option.",
                "--by",
                "agent",
                "--delegated",
                "permission",
            ]
        )
        == 3
    )
    assert expected in capsys.readouterr().out
    assert files(root) == before


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_owner_grant_then_agent_choice_uses_real_answer_command(tmp_path, capsys, layout):
    root = tmp_path / layout
    snapshot = granted_shop()
    snapshot.history = History()
    persist_snapshot(root, snapshot)
    grant_display = review_cards(load(root), ["decision/grant"])
    assert (
        run(
            [
                "answer",
                str(root),
                "decision/grant",
                "allow",
                "--seen",
                grant_display.fingerprint,
                "--said",
                "Allow this delegated choice.",
                "--by",
                "owner",
            ]
        )
        == 0
    )
    capsys.readouterr()
    permission = next(iter(load(root).history.events))
    display = review_cards(load(root), ["decision/policy"])
    assert (
        run(
            [
                "answer",
                str(root),
                "decision/policy",
                "three",
                "--seen",
                display.fingerprint,
                "--said",
                "Use three days.",
                "--by",
                "agent",
                "--delegated",
                permission,
            ]
        )
        == 0
    )
    capsys.readouterr()
    loaded = load(root)
    assert not loaded.errors
    event = next(event for event in loaded.history.events.values() if event.text("by") == "agent")
    assert event.text("delegated") == permission


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_answer_defaults_to_agent_and_cannot_impersonate_owner(tmp_path, capsys, layout):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    before = files(root)
    display = review_cards(load(root), ["decision/policy"])
    assert run(["answer", str(root), "decision/policy", "three", "--seen", display.fingerprint, "--said", "Use three days."]) == 3
    assert "missing displayed authority" in capsys.readouterr().out
    assert files(root) == before


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("arguments", [["--help"], ["--unknown"], ["decision/policy", "--seen", "x", "--said", "Yes."]])
def test_answer_help_and_usage_are_read_only(tmp_path, capsys, layout, arguments):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    before = files(root)
    with pytest.raises(SystemExit) as error:
        run(["answer", str(root), *arguments])
    assert error.value.code == (0 if arguments == ["--help"] else 2)
    capsys.readouterr()
    assert files(root) == before


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_review_binds_supplied_fills_for_answer(tmp_path, capsys, layout):
    root = tmp_path / layout
    persist_snapshot(root, delegate())
    fills: dict[str, dict[str, Value]] = {"decision/follow-up": {"duration": 10}}
    before = files(root)
    assert run(["review", str(root), "--cards", "decision/follow-up", "--fills", json.dumps(fills)]) == 0
    output = capsys.readouterr().out
    assert review_cards(load(root), ["decision/follow-up"], fills=fills).fingerprint in output
    assert "fill duration" not in output
    assert files(root) == before


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("batch", [False, True])
def test_answer_command_publishes_and_reads_back_at_owner_boundary(tmp_path, capsys, layout, batch):
    """Explicit owner attribution reaches the same real writer for single and batch choices."""
    root = tmp_path / layout
    snapshot = shop()
    choices: list[Value] = [{"decision": "decision/policy", "option": "three", "said": "Use three days."}]
    cards = ["decision/policy"]
    if batch:
        snapshot.add(Record({"kind": "decision", "id": "other", "area": "shop", "options": [{"id": "keep"}]}))
        choices.append({"decision": "decision/other", "option": "keep", "said": "Keep the remainder."})
        cards.append("decision/other")
    persist_snapshot(root, snapshot)
    display = review_cards(load(root), cards)

    args = ["answer", str(root), "--seen", display.fingerprint, "--by", "owner"]
    if batch:
        path = tmp_path / "choices.json"
        path.write_text(json.dumps(choices), encoding="utf-8")
        args.extend(["--file", str(path)])
    else:
        args.extend(["decision/policy", "three", "--said", "Use three days."])
    assert run(args) == 0
    output = capsys.readouterr().out
    assert "answers saved atomically" in output
    assert "Recorded decision/policy: Use three days." in output
    assert len(effective_answers(load(root))) == len(choices)
