"""What a clash's screens and report must not leave unsaid, and the words every other view uses for it (ogy-9x9wu slice 2)."""

from __future__ import annotations

import os
import re
from datetime import UTC, datetime, timedelta

import pytest
from git_porcelain import run_git
from tests.adapters.test_v3_resolve_screens import HOLD, answered, as_person, card, committed, on, option, patch, printed, says, shop
from tests.events.settling import clash, merge
from tests.events.test_v3_base_evidence import create

from ogy.adapters.cli import run
from ogy.storage.snapshot import load

__all__ = ["shop"]


HOLE = "<the owner's words>"


def two_answers(repo, capsys):
    """Alice chose the manager; Bob the support lead, which also raised the refund limit."""
    on(repo, "Alice", says(capsys, "approver", "manager", "the manager signs off"))
    on(repo, "Bob", says(capsys, "approver", "lead", "support lead, they are on shift"))
    merge(repo, "bob", "alice")


def settling(repo, capsys: pytest.CaptureFixture[str], choices: str, where: str = "test", name: str = "Carol") -> str:
    """The whole screen of a settlement, the lines before it too."""
    file = repo.parent / "choices.yml"
    file.write_text(f"seen: {clash(repo / 'entries').fingerprint}\nby: owner\nwhere: {where}\nchoices:\n{choices}")
    capsys.readouterr()
    run(["resolve", str(repo / "entries"), "--file", str(file), "--name", name])
    shown = capsys.readouterr()
    return shown.out + shown.err


def one(number: str, option: str, said: str = "as told") -> str:
    return f'  - {{choice: "{number}", option: {option}, said: "{said}"}}\n'


def test_the_report_says_what_it_asks_again_and_counts_no_clash_it_ended(shop, capsys):
    two_answers(shop, capsys)
    shown = settling(shop, capsys, one("1", "a") + one("2", "a"))
    assert 'Open again: "Who approves refunds?" What it rests on changed since Alice answered "Manager".' in shown, shown
    assert "see check" not in shown, shown
    capsys.readouterr()
    assert run(["check", str(shop / "entries")]) == 0
    assert "decision/approver#reopened" in capsys.readouterr().out


def test_a_card_that_was_asked_again_before_the_clash_is_not_the_settlements_news(shop, capsys):
    answered(shop / "entries", capsys, "how-long", "three", said="three", name="Dan")
    patch(HOLD, {"says": "Hold length, in the shop."})(shop / "entries")
    committed(shop, "Dan")
    two_answers(shop, capsys)
    question = "How long should the shop hold an animal?"
    assert question not in printed(shop, capsys)
    shown = settling(shop, capsys, one("1", "a") + one("2", "a"))
    assert question not in shown and 'Open again: "Who approves refunds?"' in shown, shown
    capsys.readouterr()
    run(["check", str(shop / "entries")])
    assert "decision/how-long#reopened" in capsys.readouterr().out


def test_nothing_is_asked_again_when_the_value_goes_back(shop, capsys):
    two_answers(shop, capsys)
    assert "Open again" not in settling(shop, capsys, one("1", "a") + one("2", "b"))


def test_an_answer_against_the_proposal_is_not_called_open_again(shop, capsys):
    """ogy-8ap13: a proposal left beside the answer waits for its own yes; nothing the answer rests on changed."""
    proposal = {"chose": "shop", "why": "This is what we do.", "heard": "The shop pays."}
    pays = card("Who pays?", option("shop", "Shop"), option("buyer", "Buyer"), option("split", "Split"))
    create(shop / "entries", {"decision/who-pays": {**pays, "proposal": proposal}})
    committed(shop, "Seed", "a card with a proposal")
    on(shop, "Alice", says(capsys, "who-pays", "buyer", "buyer"))
    on(shop, "Bob", says(capsys, "who-pays", "split", "split"))
    merge(shop, "bob", "alice")
    assert "Open again" not in settling(shop, capsys, one("1", "a"))


def test_a_chosen_postponement_is_one_line(shop, capsys):
    on(shop, "Alice", says(capsys, "approver", "manager", "the manager"))
    run_git(shop, "checkout", "-q", "-b", "bob", "main", ambient=os.environ)
    as_person(shop, "Bob")
    day = datetime.now(UTC) + timedelta(days=1)
    answered(shop / "entries", capsys, "approver", "--until", f"{day:%Y-%m-%d}", said="later")
    committed(shop, "Bob")
    merge(shop, "bob", "alice")
    later = re.search(r"([a-z])\. postponed", printed(shop, capsys))
    assert later
    shown = settling(shop, capsys, one("1", later[1]))
    year = "" if day.year == datetime.now(UTC).year else f" {day.year}"
    line = f"Who approves refunds? postponed until {day.day} {day:%b}{year}, no option named (Bob)."
    assert line in shown and "Open again" not in shown, shown


@pytest.mark.parametrize(
    ("choices", "where", "told"),
    [
        (one("1", "a", HOLE) + one("2", "a"), "test", f"choice 1: said still reads {HOLE}"),
        (one("1", "a") + one("2", "a"), "<session>", "where still reads <session>"),
        (
            '  - {choice: "1", option: a, said: the manager, as always}\n',
            "test",
            "choices line 1: 'as always' is not a field; put said in quotes",
        ),
        ('  - {choice: "1", option: a}\n', "test", "choices line 1: said is missing"),
        (one("1", "z") + one("2", "a"), "test", "choice 1 has no option z: a, b, c"),
    ],
    ids=["said-left", "where-left", "comma", "no-said", "wrong-letter"],
)
def test_a_choices_file_that_cannot_be_taken_says_what_is_wrong_and_writes_nothing(shop, capsys, choices, where, told):
    two_answers(shop, capsys)
    committed(shop, "Merge")
    shown = settling(shop, capsys, choices, where)
    assert told in shown and "is not asked" not in shown, shown
    assert not run_git(shop, "status", "--porcelain", "--", "entries", ambient=os.environ).strip()


def test_two_settlements_that_differ_are_named(shop, capsys):
    two_answers(shop, capsys)
    committed(shop, "Merge")
    for person, choices in (("Tess", one("1", "a", "the manager stays") + one("2", "b")), ("Uma", one("1", "b", "the lead"))):
        run_git(shop, "checkout", "-q", "-b", person.lower(), "bob", ambient=os.environ)
        as_person(shop, person)
        settling(shop, capsys, choices, name=person)
        committed(shop, person)
    merge(shop, "tess", "uma")
    shown = printed(shop, capsys)
    assert (
        """1 of 1. Who approves refunds?
  It was settled more than once, apart, and the choices differ:
    Tess, DAY, chose "Manager": "the manager stays"
    Uma, DAY, chose "Support lead": "the lead"
  a. Manager"""
        in shown
    ), shown


def test_a_value_changed_on_the_way_is_said(shop, capsys):
    on(shop, "Bob", patch(HOLD, {"value": 4}))
    on(shop, "Gina", patch(HOLD, {"value": 6}), start="bob")
    on(shop, "Hal", patch(HOLD, {"value": 9}))
    merge(shop, "gina", "hal")
    assert """1 of 1. Hold length, in days. It was 5. Two changes never met.
  a. 6   Gina, edit, DAY
         Bob had made it 4, Gina changed that to 6
  b. 9   Hal, edit, DAY
  c. 5   as before
""" in printed(shop, capsys)


def test_one_answer_given_twice_is_one_letter_and_three_answers_are_none_of_these(shop, capsys):
    on(shop, "Alice", says(capsys, "approver", "manager", "the manager"))
    on(shop, "Bob", says(capsys, "approver", "lead", "the lead"))
    on(shop, "Carol", says(capsys, "approver", "lead", "lead too"))
    merge(shop, "alice", "bob", "carol")
    shown = printed(shop, capsys)
    assert (
        """  b. Support lead   Bob, DAY: "the lead"
                    Carol, DAY: "lead too"
                    this answer also set the refund limit: 50 -> 100
  c. Neither."""
        in shown
    ), shown
    assert "Support lead (Bob and Carol; Bob's answer is the one counted). Alice's answer stays" in settling(shop, capsys, one("1", "b"))


def test_three_different_answers_are_none_of_these(shop, capsys):
    create(
        shop / "entries",
        {"decision/who-pays": card("Who pays?", option("shop", "Shop"), option("buyer", "Buyer"), option("split", "Split"))},
    )
    committed(shop, "Seed", "a card of three")
    for person, chosen in (("Alice", "shop"), ("Bob", "buyer"), ("Carol", "split")):
        on(shop, person, says(capsys, "who-pays", chosen, chosen))
    merge(shop, "alice", "bob", "carol")
    assert "  d. None of these. The question is open again.\n" in printed(shop, capsys)


def test_every_view_names_a_clash_in_words(shop, capsys):
    two_answers(shop, capsys)
    root = str(shop / "entries")
    events = [key for key, event in load(shop / "entries").history.events.items() if event.text("operation") == "answer"]
    views = (
        ["check", root],
        ["review", root],
        ["review", root, "--cards", "decision/approver"],
        ["find", root, "approver"],
        ["show", "--view", "readback", root],
        ["show", "decision/approver", root],
    )
    for arguments in views:
        capsys.readouterr()
        run(arguments)
        shown = capsys.readouterr().out
        assert "clash" in shown, arguments
        for word in ("R1.history-fork", "forked", "forks:", *(f"event {key}" for key in events), *(f"choice {key}" for key in events)):
            assert word not in shown, (arguments, word)
