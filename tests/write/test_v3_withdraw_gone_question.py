"""A rule goes with one event when the question that set it is gone, or when that question's answer sets nothing."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from tests.v3_records import command_answer
from tests.write.test_v3_withdraw_set_rule import REASON, files, lines, seed, seen, text

from ogy.effective.assignments import effective_answers, prescriptions
from ogy.storage.snapshot import load
from ogy.storage.storage import read_baseline
from ogy.write.writer import save_batch

if TYPE_CHECKING:
    from ogy.entries.model import Value

OPTIONS: list[Value] = [
    {"id": "plain", "label": "Plain", "sets": {"decision/rule": {"says": "Plain way."}, "decision/other": {"says": "Kept."}}},
    {"id": "fancy", "label": "Fancy", "sets": {"decision/rule": {"says": "Fancy way."}}},
]


def drop_question(root) -> None:
    """Withdraw `decision/question` itself: its answer stays in history and still sets `decision/rule`."""
    baseline = read_baseline(root)
    batch: Value = {
        "members": [{"address": "decision/question", "withdraw": {"reason": "The question is retired."}}],
        "inspection": {"targets": seen(baseline.snapshot, "decision/question")},
    }
    result = save_batch(root, baseline, batch)
    assert result.can_save, text(result)


def settle(root) -> None:
    """Answer `decision/question` with the option `settled`, which sets nothing, while `plain` still sets the rule."""
    baseline = read_baseline(root)
    batch: Value = {
        "members": [{"address": "decision/question", "patch": {"options": [*OPTIONS, {"id": "settled", "label": "Settled"}]}}],
        "inspection": {"targets": seen(baseline.snapshot, "decision/question")},
    }
    assert save_batch(root, baseline, batch).can_save


@pytest.fixture
def gone(tmp_path):
    root = tmp_path / "entries"
    seed(root)
    drop_question(root)
    return root


@pytest.fixture
def settled(tmp_path):
    root = tmp_path / "entries"
    seed(root)
    settle(root)
    assert command_answer(root, "decision/question", "settled") == 0
    return root


def run(root, rule="decision/rule", question="decision/question"):
    baseline = read_baseline(root)
    member: Value = {"address": rule, "withdraw": {"reason": REASON, "set_by": question}}
    live = [address for address in (rule, question) if address in baseline.snapshot.entries]
    return save_batch(root, baseline, {"members": [member], "inspection": {"targets": seen(baseline.snapshot, *live)}})


def test_a_gone_question_may_be_named_and_the_rule_goes_with_one_event(gone):
    before = load(gone)
    assert "decision/question" not in before.entries
    batch: Value = {
        "members": [{"address": "decision/rule", "withdraw": {"reason": REASON, "set_by": "decision/question"}}],
        "inspection": {"targets": seen(before, "decision/rule")},
    }
    result = save_batch(gone, read_baseline(gone), batch)
    assert result.can_save, text(result)
    after = load(gone)
    assert not after.errors
    assert "decision/rule" not in after.entries
    assert "rule" in after.reserved_ids
    events = [event for key, event in after.history.stored_events.items() if key not in before.history.stored_events]
    assert [(event.text("operation"), event.text("reason")) for event in events] == [("remove", REASON)]
    assert {item.target for item in prescriptions(after)} == {"decision/other"}
    assert any(answer.decision == "decision/question" for answer in effective_answers(after))
    assert not [line for line in lines(after) if "decision/rule" in line]


def test_a_made_up_question_is_still_refused(gone):
    before = files(gone)
    result = run(gone, question="decision/never-existed")
    assert not result.can_save
    assert "withdraw target does not exist: decision/never-existed" in text(result)
    assert files(gone) == before


def test_a_gone_question_that_never_set_the_rule_is_refused(gone):
    baseline = read_baseline(gone)
    batch: Value = {
        "members": [{"address": "decision/open", "withdraw": {"reason": REASON, "set_by": "decision/question"}}],
        "inspection": {"targets": seen(baseline.snapshot, "decision/open")},
    }
    before = files(gone)
    result = save_batch(gone, baseline, batch)
    assert not result.can_save
    assert "does not set decision/open" in text(result)
    assert files(gone) == before


def test_a_question_whose_answer_sets_nothing_may_be_named(settled):
    before = load(settled)
    result = run(settled)
    assert result.can_save, text(result)
    after = load(settled)
    assert not after.errors
    assert "decision/rule" not in after.entries
    options = {option.text("id"): option.sets() for option in after.entries["decision/question"].options()}
    assert "decision/rule" not in str(options)
    assert [line for line in lines(after) if line not in lines(before) and "decision/rule" not in line] == []
    assert [answer.option.text("id") for answer in effective_answers(after) if answer.decision == "decision/question"] == ["settled"]


def test_an_unrelated_question_is_still_refused(settled):
    before = files(settled)
    result = run(settled, question="decision/open")
    assert not result.can_save
    assert "does not set decision/rule" in text(result)
    assert files(settled) == before


def test_a_plain_withdraw_of_a_set_rule_is_still_refused(gone):
    baseline = read_baseline(gone)
    plain: Value = {
        "members": [{"address": "decision/rule", "withdraw": {"reason": REASON}}],
        "inspection": {"targets": seen(baseline.snapshot, "decision/rule")},
    }
    before = files(gone)
    result = save_batch(gone, baseline, plain)
    assert not result.can_save
    assert "set_by: decision/question" in text(result)
    assert files(gone) == before


def test_two_rules_of_one_answered_question_go_in_one_batch(settled):
    """Both remove events rewrite the question; each must not fork its history chain."""
    baseline = read_baseline(settled)
    members: list[Value] = [
        {"address": rule, "withdraw": {"reason": REASON, "set_by": "decision/question"}} for rule in ("decision/rule", "decision/other")
    ]
    targets = seen(baseline.snapshot, "decision/rule", "decision/other", "decision/question")
    batch: Value = {"members": members, "inspection": {"targets": targets}}
    result = save_batch(settled, baseline, batch)
    assert result.can_save, text(result)
    after = load(settled)
    assert not after.errors
    assert not {"decision/rule", "decision/other"} & set(after.entries)
    assert [answer.option.text("id") for answer in effective_answers(after) if answer.decision == "decision/question"] == ["settled"]
