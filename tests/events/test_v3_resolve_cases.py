"""Each clash the trials of PR 359 could not settle, or settled badly, ends by the owner's choice of each change (ogy-9x9wu)."""

from __future__ import annotations

from shutil import copytree
from typing import cast

import pytest
from tests.conftest import commit, init_repo
from tests.events.settling import (
    BEFORE,
    answer,
    answered,
    branch,
    clash,
    described,
    every_path_settles,
    field,
    merge,
    offers,
    paths,
    settle,
    take,
    write,
)
from tests.events.test_v3_base_evidence import create
from tests.write.test_v3_switches import choose
from tests.write.test_v3_writer import contents

from ogy.adapters.cli import run
from ogy.entries.model import record_data
from ogy.review.review_history import review_selection
from ogy.storage.snapshot import load

HOLD = "parameter/hold"
TERM = "term/reservation"
VALUE = f"{HOLD} value"


def option(name: str, sets: dict | None = None) -> dict:
    return {"id": name, "label": f"Choose {name}.", **({"sets": sets} if sets else {})}


def card(*options: dict) -> dict:
    return {"area": "shop", "says": "Which way?", "options": list(options)}


CARDS = {
    "hold-policy": card(option("short", {HOLD: {"value": 3}}), option("long", {HOLD: {"value": 7}})),
    "keep-five": card(option("keep", {HOLD: {"value": 5}}), option("six", {HOLD: {"value": 6}}), option("leave")),
    "deposit": card(option("yes"), option("no"), option("later")),
    "v-set": card(option("a"), option("b"), option("c", {HOLD: {"value": 9}})),
    "v-term": card(option("a"), option("b"), option("c", {TERM: {"says": "An animal kept aside."}})),
}


@pytest.fixture
def shop(tmp_path):
    """The trials' base: a parameter two cards set, a term with facts and states, and the cards."""
    repo = tmp_path / "repo"
    repo.mkdir()
    init_repo(repo)
    root = repo / "entries"
    create(root, {"area/shop": {"area": "shop", "says": "Animal reservations."}})
    create(root, {HOLD: {"area": "shop", "says": "Hold length.", "value": 5, "unit": "days"}})
    term = {
        "area": "shop",
        "says": "A reservation of one animal.",
        "avoid": ["booking"],
        "facts": {"animal": {"says": "Which animal."}, "until": {"says": "Last day."}},
    }
    create(root, {TERM: term})
    create(root, {f"decision/{name}": record for name, record in CARDS.items()})
    write(root, HOLD, {"says": "Hold length, days."})  # the entry's history starts before any branch parts
    write(root, TERM, {"says": "One animal reserved."})
    commit(repo, "base")
    return repo


def patch(fields: dict, target: str = HOLD):
    return lambda root: write(root, target, fields)


def says(decision: str, chosen: str):
    return lambda root: answer(root, decision, chosen)


def sides(shop, alice, bob, *, take_side="ours"):
    branch(shop, "alice", *alice)
    branch(shop, "bob", *bob)
    merge(shop, "alice", "bob", take_side=take_side)
    return shop / "entries"


BOTH = pytest.mark.parametrize("take_side", ["ours", "theirs"])


@BOTH
def test_adjacent_fields_that_git_cannot_merge_both_stand(shop, take_side, capsys):
    root = sides(shop, [patch({"value": 9})], [patch({"unit": "nights"})], take_side=take_side)
    assert offers(root) == {}
    assert run(["check", str(root)]) == 1
    capsys.readouterr()
    assert run(["resolve", str(root)]) == 1
    shown = capsys.readouterr().out
    assert "changed the hold: 5 -> 9" in shown and 'changed the hold, unit: "days" -> "nights"' in shown, shown
    events = len(load(root).history.events)
    take(root, {})
    assert (field(root, HOLD, "value"), field(root, HOLD, "unit")) == (9, "nights")
    assert len(load(root).history.events) == events  # nothing was chosen, so nothing is recorded


@BOTH
@pytest.mark.parametrize("swapped", [False, True])
def test_a_confirmation_against_an_edit_of_the_value_ends_by_any(shop, take_side, swapped, capsys):
    alice, bob = [says("keep-five", "keep")], [patch({"value": 9})]
    root = sides(shop, *((bob, alice) if swapped else (alice, bob)), take_side=take_side)
    assert offers(root) == {VALUE: [5, 9, BEFORE]} or offers(root) == {VALUE: [9, 5, BEFORE]}
    assert every_path_settles(shop, capsys) == 3
    take(root, {VALUE: 9})
    assert field(root, HOLD, "value") == 9
    assert answered(root) == set()  # the confirmation no longer counts, its card is open again


@BOTH
def test_two_cards_that_set_one_field_end_by_either_or_neither(shop, take_side, capsys):
    """r18."""
    root = sides(shop, [says("hold-policy", "short")], [says("v-set", "c")], take_side=take_side)
    assert every_path_settles(shop, capsys) == 3
    take(root, {VALUE: 9})
    assert field(root, HOLD, "value") == 9
    assert answered(root) == {("decision/v-set", "c")}


def test_a_confirmation_against_another_card_setting_the_value_ends_by_either(shop, capsys):
    root = sides(shop, [says("keep-five", "keep")], [says("hold-policy", "short")])
    assert every_path_settles(shop, capsys) == 3
    take(root, {VALUE: 5})
    assert answered(root) == {("decision/keep-five", "keep")}


def test_a_confirmation_and_another_field_both_stand(shop):
    root = sides(shop, [says("keep-five", "keep")], [patch({"says": "How long we hold."})])
    assert not load(root).forks
    assert answered(root) == {("decision/keep-five", "keep")}


@pytest.mark.parametrize("kept", [3, 7])
def test_two_settlements_of_one_clash_made_apart_are_asked_again(shop, kept, capsys):
    """n3: each settled the same clash differently; the question between them names both and drops nothing unasked."""
    root = sides(shop, [says("hold-policy", "short")], [says("hold-policy", "long")])
    run_merge = shop / "entries"
    branch(shop, "other", start="alice")
    take(run_merge, {"decision/hold-policy#answer": "long", VALUE: 7})
    commit(shop, "settled long")
    branch(shop, "mine", start="alice")
    take(root, {"decision/hold-policy#answer": "short", VALUE: 3})
    commit(shop, "settled short")
    merge(shop, "mine", "other")
    assert list(offers(root)) == ["decision/hold-policy#answer"]  # one question: the value follows the answer
    every_path_settles(shop, capsys)
    name = "short" if kept == 3 else "long"
    take(root, {"decision/hold-policy#answer": name})
    assert field(root, HOLD, "value") == kept
    assert answered(root) == {("decision/hold-policy", name)}


def settled_confirmation(shop):
    """Alice confirmed five, Bob edited nine, and the clash was settled for Bob."""
    root = sides(shop, [says("keep-five", "keep")], [patch({"value": 9})])
    take(root, {VALUE: 9})
    commit(shop, "settled")
    return root


def test_a_reopened_card_confirmed_again_by_someone_who_saw_neither_is_one_question(shop, capsys):
    """n4: two forks used to point at each other and nothing was accepted."""
    root = settled_confirmation(shop)
    branch(shop, "carol", says("keep-five", "keep"))
    merge(shop, "alice", "carol")
    assert set(offers(root)) == {VALUE}
    assert every_path_settles(shop, capsys) == 3
    take(root, {VALUE: 5})
    assert answered(root) == {("decision/keep-five", "keep")}


@BOTH
def test_two_confirmations_of_one_card_and_an_edit_end_by_any(shop, take_side, capsys):
    """n6."""
    branch(shop, "alice", says("keep-five", "keep"))
    branch(shop, "carol", says("keep-five", "keep"))
    branch(shop, "bob", patch({"value": 9}))
    merge(shop, "bob", "alice", "carol", take_side=take_side)
    root = shop / "entries"
    assert set(offers(root)) == {VALUE}  # the two confirmations are one answer
    every_path_settles(shop, capsys)
    after = take(root, {VALUE: 9})
    assert after.entries[HOLD].data["value"] == 9
    assert answered(root) == set()  # its value went, so no confirmation counts


def test_a_settlement_merged_with_a_branch_that_never_saw_it_is_asked_on_that_card_alone(shop, capsys):
    """l-converge a: rival answers are settled, then a third answer arrives from a branch that saw nothing."""
    branch(shop, "carol", says("deposit", "later"))
    root = sides(shop, [says("deposit", "yes")], [says("deposit", "no")])
    take(root, {"decision/deposit#answer": "yes"})
    commit(shop, "settled")
    merge(shop, "alice", "carol")
    assert offers(root) == {"decision/deposit#answer": ["yes", "later", BEFORE]} or offers(root) == {
        "decision/deposit#answer": ["later", "yes", BEFORE]
    }
    every_path_settles(shop, capsys)
    take(root, {"decision/deposit#answer": "later"})
    assert answered(root) == {("decision/deposit", "later")}


@pytest.mark.parametrize("kept", ["once", "again"])
@pytest.mark.parametrize("sets", [False, True], ids=["sets-nothing", "sets-a-value"])
def test_a_side_that_answered_twice_and_one_that_answered_once_end_by_either(shop, sets, kept, capsys):
    """extra-step-test.sh, ogy-1co6u."""
    decision, first, second, once = ("v-set", "c", "a", "b") if sets else ("deposit", "yes", "no", "later")
    root = sides(shop, [says(decision, first), says(decision, second)], [says(decision, once)])
    every_path_settles(shop, capsys)
    name = once if kept == "once" else second
    found = offers(root)
    wants = {f"decision/{decision}#answer": name}
    wants |= {question: BEFORE for question in found if question not in wants}
    take(root, wants)
    assert answered(root) == {(f"decision/{decision}", name)}


@BOTH
@pytest.mark.parametrize("kept", ["removed", "patched", BEFORE])
def test_a_part_removed_against_the_same_part_patched_ends_by_any_and_keeps_the_third_change(shop, take_side, kept, capsys):
    removed = [patch({"facts": {"until": None}}, TERM), patch({"avoid": ["lock"]}, TERM)]
    root = sides(shop, removed, [patch({"facts": {"until": {"says": "The final day."}}}, TERM)], take_side=take_side)
    assert every_path_settles(shop, capsys) == 3
    wanted = {"removed": None, "patched": {"says": "The final day."}, BEFORE: BEFORE}[kept]
    [(question, values)] = offers(root).items()
    assert question in {"term/reservation facts.until", "term/reservation facts.until.says"}
    chosen = BEFORE if kept == BEFORE else next(v for v in values if v != BEFORE and (v == wanted or (kept == "removed") == (v != wanted)))
    take(root, {question: chosen})
    assert load(root).entries[TERM].strings("avoid") == ["lock"]
    until = load(root).entries[TERM].child("facts").data.get("until")
    assert (
        (until is None)
        if kept == "removed"
        else cast("dict[str, str]", until)["says"] == ("The final day." if kept == "patched" else "Last day.")
    )


@pytest.mark.parametrize("kept", ["One.", "Other."])
def test_a_settlement_merged_by_the_side_that_lost_keeps_its_later_write(shop, kept, capsys):
    """pp round 5."""
    root = sides(shop, [patch({"says": "One."}, TERM)], [patch({"says": "Other."}, TERM)])
    take(root, {f"{TERM} says": kept})
    commit(shop, "settled")
    branch(shop, "later", patch({"avoid": ["lock"]}, TERM), start="bob")
    merge(shop, "later", "alice")
    assert offers(root) == {}
    if load(root).forks:
        take(root, {})
    assert (field(root, TERM, "says"), load(root).entries[TERM].strings("avoid")) == (kept, ["lock"])


@BOTH
def test_a_merged_version_rewritten_by_a_third_person_is_asked_on_that_field_alone(shop, take_side, capsys):
    """mm, g5."""
    branch(shop, "alice", patch({"says": "One."}, TERM))
    branch(shop, "bob", patch({"facts": {"until": {"says": "The final day."}}}, TERM))
    branch(shop, "ivy", start="alice")
    merge(shop, "ivy", "bob", take_side=take_side)
    branch(shop, "jon", patch({"facts": {"until": {"says": "J."}}}, TERM))
    merge(shop, "ivy", "jon", take_side=take_side)
    root = shop / "entries"
    assert set(offers(root)) == {"term/reservation facts.until.says"}
    every_path_settles(shop, capsys)
    take(root, {"term/reservation facts.until.says": "J."})
    assert (field(root, TERM, "says"), field(root, TERM, "facts.until.says")) == ("One.", "J.")


@BOTH
@pytest.mark.parametrize("kept", ["removed", "answer"])
def test_an_option_removed_against_the_answer_that_chose_it_ends_by_either(shop, take_side, kept, capsys):
    """r15."""
    trimmed = patch({"options": [option("a"), option("b")]}, "decision/v-term")
    root = sides(shop, [trimmed], [says("v-term", "c")], take_side=take_side)
    every_path_settles(shop, capsys)
    found = offers(root)
    question = "decision/v-term options"
    assert question in found
    two = [option("a"), option("b")]
    value = next(v for v in found[question] if v != BEFORE and (len(v) == 2) == (kept == "removed"))
    wants = {question: value} | {name: BEFORE for name in found if name != question}
    take(root, wants)
    offered = record_data(load(root).entries["decision/v-term"])["options"]
    assert len(cast("list", offered)) == (len(two) if kept == "removed" else 3)
    assert answered(root) == (set() if kept == "removed" else {("decision/v-term", "c")})


@pytest.mark.parametrize("by", ["agent", None])
def test_only_the_owner_resolves_and_a_stale_or_partial_file_changes_nothing(shop, by):
    unit = [patch({"unit": "nights"})], [patch({"unit": "weeks"})]
    root = sides(shop, [says("hold-policy", "short"), *unit[0]], [says("hold-policy", "long"), *unit[1]])
    found = clash(root)
    ids = [choice.id for choice in found.choices if not choice.when and not choice.tied]
    full = dict.fromkeys(ids, "a")
    saved = contents(root)
    refusals = [
        (settle(root, full, by=by), "by: owner"),
        (settle(root, full, seen="not-what-was-shown"), "stale seen"),
        (settle(root, {ids[0]: "a"}), "is missing"),
        (settle(root, {**full, "99": "a"}), "is not asked"),
        (settle(root, {**full, ids[0]: "z"}), "has no option z"),
    ]
    for result, words in refusals:
        assert not result.can_save and words in result.findings[0].text, (words, result.findings)
    assert contents(root) == saved


def test_the_answer_a_dropped_one_replaced_does_not_return(shop):
    answer(shop / "entries", "keep-five", "leave")
    commit(shop, "earlier answer")
    root = sides(shop, [says("keep-five", "keep")], [patch({"value": 9})])
    take(root, {VALUE: 9})
    assert answered(root) == set()
    answer(root, "keep-five", "keep")  # asked again, and answerable
    assert answered(root) == {("decision/keep-five", "keep")}


def test_a_reopened_card_waits_for_the_owner_in_review(shop, capsys):
    root = settled_confirmation(shop)
    capsys.readouterr()
    assert run(["review", str(root)]) == 0
    assert "decision/keep-five" in capsys.readouterr().out
    assert run(["check", str(root)]) == 0


def test_an_answer_that_created_an_entry_can_be_dropped_and_the_entry_is_asked(shop, capsys):
    """Both answers are offered; dropping the one that created asks whether the new entry stays or goes back."""
    limit = {"area": "shop", "says": "Most holds in a day.", "value": 20, "unit": "holds"}
    create(shop / "entries", {"decision/v-cap": card(option("a"), option("c", {"parameter/cap": limit}))})
    commit(shop, "cap card")
    root = sides(shop, [says("v-cap", "a")], [says("v-cap", "c")])
    first = clash(root).choices[0]
    assert [described(item) for _, item in first.options] == ["a", "c", "as before"]
    assert every_path_settles(shop, capsys) >= 3
    take(root, {"decision/v-cap#answer": "a", "parameter/cap ": "as before"})
    assert "parameter/cap" not in load(root).entries
    assert load(root).history.events  # its text stays in the history
    assert run(["check", str(root)]) == 0


@BOTH
def test_a_pending_answer_and_a_counting_one_made_apart_are_one_question_about_the_card(shop, take_side, capsys):
    """A pending answer holds nothing yet, but which of the two the owner meant is still theirs to say."""

    def waiting(root):
        result = choose(root, "yes", decision="decision/deposit", pending=True)
        assert result.can_save, result.findings

    sides(shop, [waiting], [says("deposit", "no")], take_side=take_side)
    assert list(offers(shop / "entries")) == ["decision/deposit#answer"]
    every_path_settles(shop, capsys)


@BOTH
@pytest.mark.parametrize("name", ["short", "long", BEFORE])
def test_rival_answers_to_one_card_that_set_one_field_are_one_question(shop, take_side, name, capsys):
    """Contradictory picks cannot be sent: the field follows the answer, and goes back with neither."""
    root = sides(shop, [says("hold-policy", "short")], [says("hold-policy", "long")], take_side=take_side)
    assert list(offers(root)) == ["decision/hold-policy#answer"]
    assert run(["resolve", str(root)]) == 1
    assert "this answer also set the hold: 5 -> 3" in capsys.readouterr().out
    assert every_path_settles(shop, capsys) == 3
    after = take(root, {"decision/hold-policy#answer": name})
    assert after.entries[HOLD].data["value"] == {"short": 3, "long": 7, BEFORE: 5}[name]


def test_an_answer_another_change_can_rule_out_says_what_it_takes_to_count(shop, capsys):
    branch(shop, "alice", says("hold-policy", "short"))
    branch(shop, "bob", says("hold-policy", "long"))
    branch(shop, "carol", says("v-set", "c"))  # another card on the same value: the value is its own question
    merge(shop, "alice", "bob", "carol")
    root = shop / "entries"
    assert list(offers(root)) == ["decision/hold-policy#answer", VALUE]
    assert run(["resolve", str(root)]) == 1
    assert "counts only if question 2 keeps 3" in capsys.readouterr().out
    every_path_settles(shop, capsys)


def test_as_before_is_what_all_changes_last_had_and_a_superseded_change_goes_with_its_side(shop, capsys):
    root = sides(shop, [patch({"value": 7}), patch({"value": 9})], [patch({"value": 8})])
    assert offers(root) == {VALUE: [9, 8, BEFORE]} or offers(root) == {VALUE: [8, 9, BEFORE]}
    assert every_path_settles(shop, capsys) == 3
    after = take(root, {VALUE: BEFORE})
    assert after.entries[HOLD].data["value"] == 5


def test_patches_of_a_removed_part_that_dispute_each_other_are_each_a_way_it_stays(shop, capsys):
    """One flat question: removed, the part as either patch leaves it with what nobody disputes, or as before."""
    said = lambda words: patch({"facts": {"until": {"says": words}}}, TERM)  # noqa: E731
    branch(shop, "alice", patch({"facts": {"until": None}}, TERM))
    branch(shop, "bob", said("Bob's day."))
    branch(shop, "carol", said("Carol's day."))
    merge(shop, "alice", "bob", "carol")
    root = shop / "entries"
    [(question, values)] = offers(root).items()
    assert question in {"term/reservation facts.until", "term/reservation facts.until.says"}
    assert len(values) == 4
    assert every_path_settles(shop, capsys) == 4


def test_a_dropped_answers_other_change_is_asked_with_its_condition_and_never_decided_alone(shop, capsys):
    create(shop / "entries", {"decision/v-two": card(option("a", {HOLD: {"value": 9, "unit": "weeks"}}), option("b"))})
    commit(shop, "a card that sets two fields")
    root = sides(shop, [says("v-two", "a")], [patch({"value": 8})])
    found = clash(root)
    first, later = found.choices
    assert (first.path, later.path) == (("value",), ("unit",))
    [(name, _), (dropped, _)] = [pair for pair in first.options if pair[1].value == 9] + [
        pair for pair in first.options if pair[1].value == 8
    ]
    assert dict(later.when) and (first.id, name) not in later.when and (first.id, dropped) in later.when
    assert run(["resolve", str(root)]) == 1
    assert "asked only if" in capsys.readouterr().out
    saved = contents(root)
    missing = settle(root, {first.id: dropped})
    assert not missing.can_save and f"choice {later.id} is missing" in missing.findings[0].text
    extra = settle(root, {first.id: name, later.id: "a"})
    assert not extra.can_save and f"choice {later.id} is not asked" in extra.findings[0].text
    assert contents(root) == saved
    assert every_path_settles(shop, capsys) == 5  # the answer stays, or each other value with the unit staying or going back
    after = take(root, {VALUE: 8, f"{HOLD} unit": BEFORE})
    assert (after.entries[HOLD].data["value"], after.entries[HOLD].data["unit"]) == (8, "days")


def test_patches_of_different_members_of_a_removed_part_are_one_way_it_stays(shop, capsys):
    create(shop / "entries", {"actor/keeper": {"area": "shop", "says": "Keeps the animals.", "nature": "human"}})
    commit(shop, "an actor")
    root = sides(
        shop,
        [patch({"facts": {"until": None}}, TERM)],
        [patch({"facts": {"until": {"says": "The final day."}}}, TERM), patch({"facts": {"until": {"source": "actor/keeper"}}}, TERM)],
    )
    [(_, values)] = offers(root).items()
    assert len(values) == 3, values  # removed, stays with both patches, as before
    assert every_path_settles(shop, capsys) == 3


def test_a_reopened_card_then_another_card_answered_by_someone_who_saw_no_settlement(shop, capsys):
    """l-converge b: the settlement meets an answer to another card on the same value, made without seeing it."""
    branch(shop, "alice", says("keep-five", "keep"))
    branch(shop, "bob", patch({"value": 9}))
    merge(shop, "bob", "alice")
    take(shop / "entries", {VALUE: 9})
    commit(shop, "bob kept his edit")
    branch(shop, "carol", says("hold-policy", "short"), start="main")
    merge(shop, "carol", "bob")
    assert list(offers(shop / "entries")) == [VALUE]
    every_path_settles(shop, capsys)


@BOTH
@pytest.mark.parametrize("removals", [1, 2])
def test_a_part_settled_as_before_is_asked_again_when_an_unseen_change_inside_it_arrives(shop, take_side, removals, capsys):
    """The settlement wrote the whole part back; a third person's change inside it is never dropped by that."""
    removed = patch({"facts": {"until": None}}, TERM)
    other = removed if removals == 2 else patch({"facts": {"until": {"says": "B."}}}, TERM)
    root = shop / "entries"
    branch(shop, "alice", removed)
    branch(shop, "bob", other)
    branch(shop, "carol", patch({"facts": {"until": {"says": "C."}}}, TERM))
    merge(shop, "alice", "bob", take_side=take_side)
    take(root, {"term/reservation facts.until": BEFORE})
    commit(shop, "settled")
    merge(shop, "alice", "carol", take_side=take_side)
    assert run(["check", str(root)]) == 1
    capsys.readouterr()
    found = offers(root)
    assert "term/reservation facts.until" in found
    kept = next(value for value in found["term/reservation facts.until"] if value != BEFORE and "C." in str(value))
    take(root, {"term/reservation facts.until": kept})
    assert field(root, TERM, "facts.until.says") == "C."
    assert run(["check", str(root)]) == 0


@BOTH
def test_members_added_apart_are_stored_in_one_order_whichever_side_git_kept(shop, take_side, capsys):
    root = shop / "entries"
    branch(shop, "alice", patch({"facts": {"who": {"says": "Which adopter."}}}, TERM))
    branch(shop, "bob", patch({"facts": {"why": {"says": "Why held."}}}, TERM))
    merge(shop, "alice", "bob", take_side=take_side)
    assert offers(root) == {}
    if run(["check", str(root)]):
        take(root, {})
    capsys.readouterr()
    facts = record_data(load(root).entries[TERM])["facts"]
    assert list(cast("dict[str, object]", facts)) == ["animal", "until", "who", "why"]


MID = option("mid", {HOLD: {"value": 4}})


@BOTH
@pytest.mark.parametrize("swapped", [False, True])
@pytest.mark.parametrize("before", ["long", None], ids=["answered-before", "never-answered"])
def test_an_option_added_and_answered_on_one_side_ends_by_any_choice(shop, take_side, swapped, before, capsys):
    """ogy-8ap13: the added option stays whichever side is chosen, and the question just settled is not asked again."""
    if before:
        answer(shop / "entries", "hold-policy", before)  # answered before the two parted
        commit(shop, before)
    adds = [patch({"options": [*CARDS["hold-policy"]["options"], MID]}, "decision/hold-policy"), says("hold-policy", "mid")]
    other = [says("hold-policy", "short")]
    root = sides(shop, *((other, adds) if swapped else (adds, other)), take_side=take_side)
    assert every_path_settles(shop, capsys) == 3
    for number, picks in enumerate(paths(clash(root))):
        copy = shop.parent / f"kept-{number}" / "entries"
        copytree(root, copy)
        assert settle(copy, picks).can_save
        after = load(copy)
        assert [item.text("id") for item in after.entries["decision/hold-policy"].options()] == ["short", "long", "mid"]
        chosen = {name for _, name in answered(copy)}
        assert not chosen or "decision/hold-policy" not in review_selection(after), chosen
