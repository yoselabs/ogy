"""Competing answers, connected targets and the cases still refused (decision/resolve-history-fork)."""

from shutil import copytree

import pytest
from tests.events.test_v3_concurrent_observers import answered_apart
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


@pytest.mark.parametrize("sets", [False, True], ids=["sets-nothing", "sets-a-value"])
def test_a_side_that_answered_twice_resolves_to_its_latest_answer_and_names_it(tmp_path, sets):
    merged = answered_apart(tmp_path, ("apply", "omit"), ("apply",), sets=sets)
    root = tmp_path / "entries"
    tips = [key for key in fork_tips(merged, DECISION) if not any(edge.text("event") == key for edge in edges(merged))]
    again = next(key for key in tips if option_of(merged, key) == "omit")
    once = next(key for key in tips if key != again)
    before = contents(root)
    refusal = resolve(root, DECISION, once)
    assert not refusal.can_save and f"keep {again} instead" in refusal.findings[0].text, refusal.findings
    assert contents(root) == before
    assert_resolves(root, again)


@pytest.mark.parametrize("which", [0, 1])
def test_two_sides_that_both_answered_twice_resolve_to_either(tmp_path, which):
    merged = answered_apart(tmp_path, ("apply", "omit"), ("omit", "apply"), sets=False)
    tips = [key for key in fork_tips(merged, DECISION) if not any(edge.text("event") == key for edge in edges(merged))]
    assert_resolves(tmp_path / "entries", tips[which])


def assert_resolves(root, keep):
    result = resolve(root, DECISION, keep)
    assert result.can_save, result.findings
    after = load(root)
    assert not after.errors and not after.forks, (after.errors, after.forks)
    assert [answer.id for answer in effective_answers(after)] == [keep]
    assert choose(root, "third").can_save
    assert not load(root).forks
    assert [option_of(load(root), answer.id) for answer in effective_answers(load(root))] == ["third"]


def edges(snapshot):
    return [edge for event in snapshot.history.events.values() for name in ("follows", "supersedes") for edge in event.records(name)]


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


def test_the_only_answer_on_a_discarded_line_is_set_aside_and_its_card_reopens(tmp_path):
    root = merged_fork(tmp_path, "roots")
    snapshot = load(root)
    put = next(key for key in snapshot.forks[ANIMAL] if snapshot.history.events[key].text("operation") == "put")
    lost = next(key for key in snapshot.forks[ANIMAL] if key != put)
    result = resolve(root, ANIMAL, put)
    assert result.can_save, result.findings
    after = load(root)
    assert not after.errors and not after.forks
    assert answer_states(after)(lost) == "set aside"
    assert not effective_answers(after)


def test_images_that_differ_load_as_a_fork_resolve_cannot_yet_settle(tmp_path):
    """Each side's version is filed, so nothing dangles; the dropped answer's own change waits for a decision per change (ogy-9x9wu)."""
    root = merged_fork(tmp_path, "differ")
    snapshot = load(root)
    assert not snapshot.errors
    assert snapshot.forks.keys() == {DECISION}
    keep = next(key for key in fork_tips(snapshot, DECISION) if option_of(snapshot, key) == "omit")
    saved = contents(root)
    result = resolve(root, DECISION, keep)
    assert not result.can_save
    assert "is not part of this clash" in result.findings[0].text and "Undo the merge in Git" in result.findings[0].text
    assert contents(root) == saved
