"""Competing answers, connected targets and the cases still refused (decision/resolve-history-fork)."""

from shutil import copytree

import pytest
from tests.events.test_v3_forks import merged_fork
from tests.events.test_v3_resolve import withdraw
from tests.write.test_v3_switches import choose
from tests.write.test_v3_writer import contents

from ogy.check.checks import check
from ogy.effective.assignments import answer_states, effective_answers, prescriptions
from ogy.entries.forks import fork_seen
from ogy.review.review_cards import review_cards
from ogy.show.show_readback import readback_view
from ogy.storage.snapshot import load
from ogy.write.resolve import resolve_fork

DECISION = "decision/policy"
ANIMAL = "term/animal"


def fork_tips(snapshot, target):
    return sorted(key for key in snapshot.forks[target])


def option_of(snapshot, key):
    return snapshot.history.events[key].child("choice").text("option")


def resolve(root, target, keep, *, shown=None):
    snapshot = load(root)
    shown = shown or fork_seen(target, snapshot.forks[target])
    return resolve_fork(root, target, keep, shown, said="Keep that answer.", where="test", by="owner")


@pytest.mark.parametrize("target", [DECISION, ANIMAL])
@pytest.mark.parametrize("which", [0, 1])
def test_competing_answers_end_by_either_choice_through_either_target(tmp_path, target, which):
    root = merged_fork(tmp_path, "heads")
    before = load(root)
    assert before.forks.keys() == {DECISION, ANIMAL}
    keep = fork_tips(before, target)[which]
    loser = next(key for key in fork_tips(before, target) if key != keep)
    result = resolve(root, target, keep)
    assert result.can_save, result.findings
    after = load(root)
    assert not after.errors, after.errors
    assert not after.forks  # both connected targets are settled by the one event
    assert set(before.history.stored_events) < set(after.history.stored_events)
    assert after.history.set_aside == {loser}
    assert loser in after.history.stored_events  # retained, not counted
    assert [answer.id for answer in effective_answers(after)] == [keep]
    assert {item.answer for item in prescriptions(after)} == {keep}
    state = answer_states(after)
    assert (state(keep), state(loser)) == ("effective", "set aside")
    assert "set aside" in readback_view(after)
    assert [finding for finding in check(after) if finding.category == "integrity"] == []
    assert not [card for card in review_cards(after, [DECISION]).render().splitlines() if "fork" in card]
    other = "omit" if option_of(after, keep) == "apply" else "apply"
    assert choose(root, other).can_save  # a later switch still works
    assert [option_of(load(root), answer.id) for answer in effective_answers(load(root))][-1] == other
    assert withdraw(root, "area/work").can_save
    assert not load(root).errors


def test_competing_answers_on_options_that_set_nothing_settle_the_decision_alone(tmp_path):
    root = merged_fork(tmp_path, "decisions")
    before = load(root)
    assert before.forks.keys() == {DECISION}
    keep, loser = fork_tips(before, DECISION)
    result = resolve(root, DECISION, keep)
    assert result.can_save, result.findings
    after = load(root)
    assert not after.errors and not after.forks
    assert after.history.set_aside == {loser}
    assert [answer.id for answer in effective_answers(after)] == [keep]
    assert choose(root, "omit" if option_of(after, keep) == "apply" else "apply").can_save


def test_two_answer_resolutions_made_apart_resolve_again_without_losing_the_kept_answer(tmp_path):
    root = merged_fork(tmp_path, "heads")
    session = tmp_path / "other" / "entries"
    copytree(root, session)
    first, second = fork_tips(load(root), DECISION)
    assert resolve(root, DECISION, first).can_save
    assert resolve(session, DECISION, second).can_save
    copytree(session / "history", root / "history", dirs_exist_ok=True)
    merged = load(root)
    assert not merged.errors, merged.errors
    assert DECISION in merged.forks
    assert not merged.history.set_aside or merged.forks  # while forked nothing is trusted
    chosen = next(key for key in fork_tips(merged, DECISION) if merged.history.events[key].child("resolve").text("keep") == second)
    assert resolve(root, DECISION, chosen).can_save
    final = load(root)
    assert not final.errors and not final.forks
    # The first resolve was set aside, so its own discard of `second` decides nothing: only `first` is out.
    assert final.history.set_aside == {first, next(key for key in merged.forks[DECISION] if key != chosen)}
    assert [answer.id for answer in effective_answers(final)] == [second]


def test_the_only_answer_on_a_discarded_line_is_not_set_aside(tmp_path):
    root = merged_fork(tmp_path, "roots")
    snapshot = load(root)
    put = next(key for key in snapshot.forks[ANIMAL] if snapshot.history.events[key].text("operation") == "put")
    saved = contents(root)
    refused = resolve(root, ANIMAL, put)
    assert not refused.can_save
    assert "only answer" in refused.findings[0].text and DECISION in refused.findings[0].text
    assert contents(root) == saved


def test_images_that_differ_leave_a_dangling_reference_resolve_cannot_reach(tmp_path):
    root = merged_fork(tmp_path, "differ")
    snapshot = load(root)
    assert any("dangling history reference" in error.text for error in snapshot.errors)
    assert not snapshot.forks
    saved = contents(root)
    result = resolve_fork(root, ANIMAL, "0" * 32, "x", said="Keep that.", where="test", by="owner")
    assert not result.can_save
    assert contents(root) == saved
