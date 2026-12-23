"""`withdraw: {reason, set_by}` removes a rule an answered question sets, in one write, and the answer stays in force."""

from __future__ import annotations

from typing import cast

import pytest
from tests.v3_records import command_answer, files

from ogy.check.checks import check
from ogy.effective.assignments import effective_answers, effective_snapshot, prescriptions
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Value, record_data
from ogy.entries.records import thaw_value
from ogy.review.review_cards import review_cards
from ogy.review.review_history import dependency_changes
from ogy.storage.snapshot import load
from ogy.storage.storage import read_baseline
from ogy.write.transactions import preview_batch
from ogy.write.writer import save_batch

REASON = "The question holds the answer; the rule only repeated it."


def seed(root):
    """`question` is answered `plain`, which sets the `says` of `rule`; `citer` cites `rule`; `open` is still unanswered."""
    members: list[dict[str, Value]] = [
        {"address": "area/work", "create": {"area": "work", "says": "Work."}},
        {
            "address": "decision/question",
            "create": {
                "area": "work",
                "says": "Which way?",
                "src": [{"location": "question.md"}],
                "options": [
                    {
                        "id": "plain",
                        "label": "Plain",
                        "sets": {"decision/rule": {"says": "Plain way."}, "decision/other": {"says": "Kept."}},
                    },
                    {"id": "fancy", "label": "Fancy", "sets": {"decision/rule": {"says": "Fancy way."}}},
                ],
            },
        },
        {
            "address": "decision/rule",
            "create": {
                "area": "work",
                "says": "x",
                "because": ["decision/question"],
                "src": [{"location": "rule.md"}],
                "applies_to": ["decision/open"],
                "options": [{"id": "keep"}, {"id": "drop"}],
            },
        },
        {"address": "decision/other", "create": {"area": "work", "says": "y", "options": [{"id": "keep"}]}},
        {"address": "decision/citer", "create": {"area": "work", "says": "Why?", "because": ["decision/rule"], "options": [{"id": "x"}]}},
        {"address": "decision/open", "create": {"area": "work", "says": "Still open?", "options": [{"id": "y"}, {"id": "z"}]}},
    ]
    batch: Value = {"members": [*members], "inspection": {"absent": [member["address"] for member in members]}}
    assert save_batch(root, read_baseline(root, bootstrap=True), batch).can_save
    assert command_answer(root, "decision/question", "plain") == 0
    assert command_answer(root, "decision/rule", "keep") == 0


def seen(snapshot, *addresses) -> list[Value]:
    return [{"address": address, "seen": fingerprint(record_data(snapshot.entries[address]))} for address in addresses]


def withdraw_batch(snapshot, rule="decision/rule", question="decision/question") -> dict[str, Value]:
    member: Value = {"address": rule, "withdraw": {"reason": REASON, "set_by": question}}
    return {"members": [member], "inspection": {"targets": seen(snapshot, rule, question)}}


def withdraw(root, **names):
    baseline = read_baseline(root)
    return save_batch(root, baseline, withdraw_batch(baseline.snapshot, **names))


def lines(snapshot):
    return sorted(finding.line().split(" snapshot:")[0] for finding in check(snapshot))


def text(result) -> str:
    return "\n".join(str(finding.text) for finding in result.findings)


@pytest.fixture
def kb(tmp_path):
    root = tmp_path / "entries"
    seed(root)
    return root


def test_the_rule_goes_and_the_question_keeps_its_answer_and_its_cards(kb):
    open_before = set(review_cards(load(kb), ["decision/open"]).card_fingerprints)
    assert withdraw(kb).can_save
    after = load(kb)
    assert not after.errors
    assert "decision/rule" not in after.entries
    assert not (kb / "decision/rule.yml").exists()
    assert [answer.decision for answer in effective_answers(after) if answer.decision == "decision/question"] == ["decision/question"]
    assert {item.target for item in prescriptions(after)} == {"decision/other"}
    held = [answer for answer in effective_answers(after) if answer.decision in after.entries]
    assert [dependency_changes(after, effective_snapshot(after), answer) for answer in held] == [set(), set()][: len(held)]
    assert set(review_cards(after, ["decision/open"]).card_fingerprints) == open_before
    assert not [line for line in lines(after) if "decision/rule" in line and "decision/question" in line]
    assert command_answer(kb, "decision/open", "y") == 0


def test_no_question_reopens_and_none_is_waiting_that_was_not_before(kb):
    before = load(kb)
    assert withdraw(kb).can_save
    after = load(kb)
    reopened = [line for line in lines(after) if line not in lines(before) and "rule" not in line]
    assert reopened == []


def test_the_question_loses_the_rule_from_every_option_and_gains_its_sources(kb):
    assert withdraw(kb).can_save
    question = load(kb).entries["decision/question"]
    sets = {option.text("id"): thaw_value(option.sets()) for option in question.options()}
    assert sets == {"plain": {"decision/other": {"says": "Kept."}}, "fancy": {}}
    assert [source["location"] for source in cast("list[dict[str, str]]", record_data(question)["src"])] == ["question.md", "rule.md"]
    assert question.strings("applies_to") == ["decision/open"]


def test_a_citer_of_the_rule_cites_the_question_in_the_same_write(kb):
    assert withdraw(kb).can_save
    after = load(kb)
    assert after.entries["decision/citer"].value("because") == ["decision/question"]
    assert "decision/rule" not in "".join(path.read_text() for path in kb.rglob("*.yml") if "history" not in path.parts)


def test_one_event_names_the_reason_and_the_fingerprints_it_rewrote(kb):
    before = load(kb)
    old = {address: fingerprint(record_data(before.entries[address])) for address in ("decision/question", "decision/citer")}
    assert withdraw(kb).can_save
    after = load(kb)
    events = [event for key, event in after.history.stored_events.items() if key not in before.history.stored_events]
    assert [event.text("operation") for event in events] == ["remove"]
    assert events[0].text("reason") == REASON
    assert list(events[0].child("before").data) == ["decision/rule"]
    new = {address: fingerprint(record_data(after.entries[address])) for address in old}
    assert dict(events[0].child("content").data) == {old[address]: new[address] for address in old}


def test_the_id_is_reserved_and_find_lists_the_rule_as_removed(kb):
    assert withdraw(kb).can_save
    after = load(kb)
    assert "rule" in after.reserved_ids
    create: Value = {
        "members": [{"address": "decision/rule", "create": {"area": "work", "options": [{"id": "a"}]}}],
        "inspection": {"absent": ["decision/rule"]},
    }
    assert not save_batch(kb, read_baseline(kb), create).can_save


def test_a_second_write_after_the_withdrawal_still_reads_the_whole_history(kb):
    assert withdraw(kb).can_save
    baseline = read_baseline(kb)
    batch: Value = {
        "members": [{"address": "decision/question", "patch": {"says": "Which way now?"}}],
        "inspection": {"targets": seen(baseline.snapshot, "decision/question")},
    }
    result = save_batch(kb, baseline, batch)
    assert not load(kb).errors
    assert not result.can_save or not load(kb).errors


def test_a_question_that_does_not_set_the_rule_is_refused_and_nothing_is_written(kb):
    before = files(kb)
    result = withdraw(kb, question="decision/open")
    assert not result.can_save
    assert "does not set decision/rule" in text(result)
    assert files(kb) == before


def test_an_unanswered_option_alone_does_not_license_the_withdrawal(kb):
    other = kb.parent / "other"
    seed(other)
    assert command_answer(other, "decision/open", "y") == 0
    before = files(kb)
    batch = withdraw_batch(read_baseline(kb).snapshot, rule="decision/other", question="decision/open")
    result = save_batch(kb, read_baseline(kb), batch)
    assert not result.can_save
    assert files(kb) == before


def test_a_plain_withdraw_of_a_set_rule_is_refused_and_names_the_form(kb):
    baseline = read_baseline(kb)
    gone: Value = {
        "members": [{"address": "decision/rule", "withdraw": {"reason": REASON}}],
        "inspection": {"targets": seen(baseline.snapshot, "decision/rule")},
    }
    before = files(kb)
    result = save_batch(kb, baseline, gone)
    assert not result.can_save
    assert "set_by: decision/question" in text(result)
    assert files(kb) == before


def test_the_question_needs_its_own_seen_and_the_batch_stands_alone(kb):
    baseline = read_baseline(kb)
    batch = withdraw_batch(baseline.snapshot)
    batch["inspection"] = {"targets": seen(baseline.snapshot, "decision/rule")}
    before = files(kb)
    assert "seen of decision/question" in text(save_batch(kb, baseline, batch))
    mixed: Value = {
        "members": [*cast("list[Value]", batch["members"]), {"address": "decision/open", "patch": {"says": "Again?"}}],
        "inspection": {"targets": seen(baseline.snapshot, "decision/rule", "decision/question", "decision/open")},
    }
    assert "stands alone" in text(save_batch(kb, baseline, mixed))
    assert files(kb) == before


def test_a_preview_shows_the_result_and_writes_nothing(kb):
    baseline, before = read_baseline(kb), files(kb)
    preview = preview_batch(baseline.snapshot, withdraw_batch(baseline.snapshot))
    assert preview.snapshot is not None
    assert "decision/rule" not in preview.snapshot.entries
    assert files(kb) == before


def test_an_older_form_of_the_question_is_followed_too(kb):
    baseline = read_baseline(kb)
    edit: Value = {
        "members": [{"address": "decision/question", "patch": {"src": [{"location": "question.md"}, {"location": "more.md"}]}}],
        "inspection": {"targets": seen(baseline.snapshot, "decision/question")},
    }
    assert save_batch(kb, baseline, edit).can_save
    assert command_answer(kb, "decision/question", "plain") == 0
    result = withdraw(kb)
    assert result.can_save, text(result)
    after = load(kb)
    assert not after.errors
    assert {item.target for item in prescriptions(after)} == {"decision/other"}
    assert not [line for line in lines(after) if "dangling" in line or "orphan" in line]


def test_a_second_withdrawal_for_a_question_with_a_move_before_it_is_accepted(kb):
    """The move event keeps its base; two withdrawals rewrite the question twice, and every form leads on to the last one."""
    baseline = read_baseline(kb)
    create: Value = {
        "members": [{"address": "area/elsewhere", "create": {"area": "elsewhere", "says": "Elsewhere."}}],
        "inspection": {"absent": ["area/elsewhere"]},
    }
    assert save_batch(kb, baseline, create).can_save
    baseline = read_baseline(kb)
    move: Value = {
        "members": [{"address": "decision/question", "move": {"area": "elsewhere"}}],
        "inspection": {"targets": seen(baseline.snapshot, "decision/question")},
    }
    assert save_batch(kb, baseline, move).can_save
    assert withdraw(kb).can_save
    again = withdraw(kb, rule="decision/other")
    assert again.can_save, text(again)
    after = load(kb)
    assert not after.errors
    assert {item.target for item in prescriptions(after)} == set()


@pytest.mark.parametrize(
    "patch", [{"src": [{"location": "question.md"}, {"location": "rule.md"}, {"location": "more.md"}]}, {"because": ["decision/open"]}]
)
def test_editing_the_question_that_took_over_the_rule_reopens_no_card(kb, patch):
    assert withdraw(kb).can_save
    baseline = read_baseline(kb)
    edit: Value = {
        "members": [{"address": "decision/question", "patch": patch}],
        "inspection": {"targets": seen(baseline.snapshot, "decision/question")},
    }
    result = save_batch(kb, baseline, edit)
    assert result.can_save, text(result)
    after = load(kb)
    held = [answer for answer in effective_answers(after) if answer.decision == "decision/question"]
    assert held
    assert [dependency_changes(after, effective_snapshot(after), answer) for answer in held] == [set()] * len(held)
