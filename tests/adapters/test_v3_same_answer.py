"""One answer given twice, apart, is no clash: it counts once, both people stay, and the merge says so (decision/same-answer-twice)."""

from __future__ import annotations

import os
import re
from datetime import UTC, datetime, timedelta

import any_yaml
import pytest
from git_porcelain import run_git
from tests.adapters.test_v3_resolve_screens import LIMIT, answered, as_person, card, committed, on, option, patch, says, shop
from tests.conftest import init_repo
from tests.events.settling import clash, merge, paths, settle
from tests.events.test_v3_base_evidence import create

from ogy.adapters.cli import run
from ogy.effective.agreement import agreement_text
from ogy.effective.assignments import effective_answers, pending_answers
from ogy.storage.snapshot import load

__all__ = ["shop"]

APPROVER = "decision/approver"
QUEUE = "parameter/queue-length"
SPARE = "parameter/spare-room"
TOLD = 'the same answer twice, counted once: "Who approves refunds?" Support lead (Alice and Bob); nothing to settle'


def lead(capsys, said: str = "the lead"):
    """The answer that also raises the refund limit."""
    return says(capsys, "approver", "lead", said)


def filled(capsys, cap: int, said: str):
    """An answer to a card whose option takes a value: reviewed with the value, then answered with it."""

    def write(root):
        capsys.readouterr()
        assert run(["review", str(root), "--cards", "decision/cap", "--fills", f"decision/cap: {{cap: {cap}}}"]) == 0
        seen = re.search(r"Display fingerprint: (\w+)", capsys.readouterr().out)
        assert seen is not None
        command = ["answer", str(root), "decision/cap", "set", "--fills", f"cap: {cap}", "--seen", seen[1], "--said", said]
        assert run([*command, "--by", "owner", "--name", said.capitalize()]) == 0, capsys.readouterr()

    return write


def later(capsys, decision: str, chosen: str, day: datetime):
    return lambda root: answered(root, capsys, decision, chosen, "--until", f"{day:%Y-%m-%d}", said="later")


def checked(repo, capsys, code: int = 0) -> str:
    capsys.readouterr()
    assert run(["check", str(repo / "entries")]) == code, capsys.readouterr()
    printed: str = capsys.readouterr().out
    return printed


def agreed(repo, decision: str = APPROVER) -> str:
    return agreement_text(load(repo / "entries"), decision)


def counted(repo, decision: str = APPROVER, *, postponed: bool = False) -> list[str]:
    snapshot = load(repo / "entries")
    assert not snapshot.errors and not snapshot.forks, (snapshot.errors, snapshot.forks)
    answers = pending_answers(snapshot) if postponed else effective_answers(snapshot)
    return [answer.option.text("id") for answer in answers if answer.decision == decision]


def twice(repo, capsys, first="Alice", second="Bob"):
    on(repo, first, lead(capsys))
    on(repo, second, lead(capsys, "lead, yes"))
    merge(repo, second.lower(), first.lower())


def limit(repo) -> object:
    return load(repo / "entries").entries[LIMIT].value("value")


def test_the_same_answer_twice_counts_once_and_the_merge_is_told_until_the_next_commit(shop, capsys):
    twice(shop, capsys)
    assert counted(shop) == ["lead"]
    assert limit(shop) == 100
    assert agreed(shop) == "Alice, Bob"
    shown = checked(shop, capsys)
    assert shown.count(TOLD) == 1, shown
    assert "approver#question" not in shown and "approver#reopened" not in shown, shown
    capsys.readouterr()
    assert run(["show", APPROVER, str(shop / "entries")]) == 0
    history = capsys.readouterr().out
    assert "lead, yes" in history and "the lead" in history
    assert history.count("status: effective") == 2 and "superseded" not in history, history
    patch("area/shop", {"says": "Written after."})(shop / "entries")
    committed(shop, "Bob")
    assert "same answer" not in checked(shop, capsys)


@pytest.mark.parametrize("flipped", ["manager", "lead"], ids=["switched", "confirmed"])
def test_an_answer_after_the_merge_replaces_both(shop, capsys, flipped):
    twice(shop, capsys)
    answered(shop / "entries", capsys, "approver", flipped, said="now this", name="Carol")
    assert counted(shop) == [flipped]
    assert limit(shop) == (100 if flipped == "lead" else 50)
    assert agreed(shop) == "Carol"
    assert "same answer" not in checked(shop, capsys)
    answered(shop / "entries", capsys, "approver", "lead" if flipped == "manager" else "manager", said="back", name="Carol")
    assert len(counted(shop)) == 1
    checked(shop, capsys)


def test_a_flip_one_person_made_before_the_merge_is_still_asked(shop, capsys):
    on(shop, "Alice", lead(capsys))
    on(shop, "Bob", lead(capsys), says(capsys, "approver", "manager", "no, the manager"))
    merge(shop, "bob", "alice")
    assert APPROVER in load(shop / "entries").forks
    assert "clash on" in checked(shop, capsys, 1)


def test_three_people_and_a_branch_that_comes_later(shop, capsys):
    on(shop, "Alice", lead(capsys))
    on(shop, "Bob", lead(capsys))
    on(shop, "Carol", lead(capsys))
    on(shop, "Dan", lead(capsys))
    merge(shop, "carol", "bob", "alice")
    assert counted(shop) == ["lead"]
    assert agreed(shop) == "Alice, Bob, Carol"
    assert "Support lead (Alice and Bob and Carol)" in checked(shop, capsys)
    committed(shop, "Carol")
    merge(shop, "carol", "dan")
    assert counted(shop) == ["lead"]
    assert agreed(shop) == "Alice, Bob, Carol, Dan"
    checked(shop, capsys)


def test_the_same_answer_against_a_different_one_is_one_clash_that_keeps_both_names(shop, capsys):
    on(shop, "Alice", lead(capsys))
    on(shop, "Bob", lead(capsys))
    on(shop, "Carol", says(capsys, "approver", "manager", "the manager"))
    merge(shop, "carol", "bob", "alice")
    found = clash(shop / "entries")
    [asked] = [choice for choice in found.choices if choice.target == APPROVER]
    [(number, _)] = [
        (name, item)
        for name, item in asked.options
        if not item.as_before and isinstance(item.value, dict) and item.value["option"] == "lead"
    ]
    choices = shop.parent / "choices.yml"
    choices.write_text(f'seen: {found.fingerprint}\nby: owner\nchoices:\n  - {{choice: "1", option: {number}, said: lead}}\n')
    assert run(["resolve", str(shop / "entries"), "--file", str(choices), "--name", "Carol"]) == 0, capsys.readouterr()
    assert counted(shop) == ["lead"]
    assert agreed(shop) == "Alice, Bob"


def test_two_postponements_to_one_date_count_once(shop, capsys):
    day = datetime.now(UTC) + timedelta(days=1)
    on(shop, "Alice", later(capsys, "approver", "lead", day))
    on(shop, "Bob", later(capsys, "approver", "lead", day))
    merge(shop, "bob", "alice")
    assert counted(shop, postponed=True) == ["lead"]
    assert agreed(shop).count("postponed until") == 2
    assert "counted once" in checked(shop, capsys)
    answered(shop / "entries", capsys, "approver", "lead", said="now", name="Carol")
    assert counted(shop) == ["lead"]
    assert counted(shop, postponed=True) == []


@pytest.mark.parametrize("days", [None, 2], ids=["answered-against-postponed", "two-dates"])
def test_one_of_the_two_postponed_is_still_a_clash(shop, capsys, days):
    now = datetime.now(UTC)
    on(shop, "Alice", later(capsys, "approver", "lead", now + timedelta(days=days)) if days else lead(capsys))
    on(shop, "Bob", later(capsys, "approver", "lead", now + timedelta(days=1)))
    merge(shop, "bob", "alice")
    assert APPROVER in load(shop / "entries").forks


def test_an_option_that_read_differently_to_each_is_still_a_clash(shop, capsys):
    reworded = {"options": [option("manager", "Manager"), option("lead", "Lead of support", {LIMIT: {"value": 100}})]}
    on(shop, "Alice", lead(capsys))
    on(shop, "Bob", patch(APPROVER, reworded), lead(capsys))
    merge(shop, "bob", "alice")
    assert APPROVER in load(shop / "entries").forks


def test_different_fills_are_still_a_clash(shop, capsys):
    create(
        shop / "entries",
        {"decision/cap": card("What is the cap?", option("set", "Set it", {LIMIT: {"value": {"fill": "cap"}}}))},
    )
    committed(shop, "Seed", "a card with a fill")
    on(shop, "Alice", filled(capsys, 60, "sixty"))
    on(shop, "Bob", filled(capsys, 70, "seventy"))
    merge(shop, "bob", "alice")
    assert "decision/cap" in load(shop / "entries").forks


def test_an_answer_that_creates_an_entry_given_twice_creates_it_once(shop, capsys):
    made = {QUEUE: {"area": "shop", "says": "Queue length.", "value": 3, "unit": "days"}}
    queue = {"kind": "decision", "id": "queue", **card("Keep a queue?", option("yes", "Yes", made), option("no", "No"))}
    any_yaml.replace(shop / "entries" / "decision" / "queue.yml", queue)
    committed(shop, "Seed", "a card that creates")
    on(shop, "Alice", says(capsys, "queue", "yes", "yes"))
    on(shop, "Bob", says(capsys, "queue", "yes", "yes please"))
    merge(shop, "bob", "alice")
    assert counted(shop, "decision/queue") == ["yes"]
    assert QUEUE in load(shop / "entries").entries
    checked(shop, capsys)
    answered(shop / "entries", capsys, "queue", "no", said="no", name="Carol")
    assert QUEUE not in load(shop / "entries").entries
    checked(shop, capsys)
    answered(shop / "entries", capsys, "queue", "yes", said="yes again", name="Carol")
    assert QUEUE in load(shop / "entries").entries
    checked(shop, capsys)


def test_an_answer_that_withdraws_an_entry_given_twice_withdraws_it_once(shop, capsys):
    options = (option("yes", "Yes", {SPARE: None}), option("no", "No"))
    create(shop / "entries", {SPARE: {"area": "shop", "says": "Spare room.", "value": 1, "unit": "days"}})
    drop = {"kind": "decision", "id": "drop", **card("Drop the spare room?", *options)}
    any_yaml.replace(shop / "entries" / "decision" / "drop.yml", drop)
    committed(shop, "Seed", "a card that withdraws")
    on(shop, "Alice", says(capsys, "drop", "yes", "yes"))
    on(shop, "Bob", says(capsys, "drop", "yes", "yes please"))
    merge(shop, "bob", "alice")
    assert counted(shop, "decision/drop") == ["yes"]
    assert SPARE not in load(shop / "entries").entries
    checked(shop, capsys)


def granting(shop, capsys) -> None:
    grant = {**option("agent", "The agent decides"), "delegates": {"targets": [APPROVER], "when": {"text": "Only reversible changes."}}}
    create(shop / "entries", {"decision/delegate": card("May an agent choose the approver?", grant, option("no", "No"))})
    committed(shop, "Seed", "a grant")
    on(shop, "Seeded", says(capsys, "delegate", "agent", "yes"), start="main")


def under_grant(capsys, repo):
    def write(root):
        capsys.readouterr()
        assert run(["review", str(root), "--cards", APPROVER]) == 0
        shown = capsys.readouterr().out
        seen = re.search(r"Display fingerprint: (\w+)", shown)
        assert seen is not None
        grant = next(a.id for a in effective_answers(load(root)) if a.decision == "decision/delegate")
        command = ["answer", str(root), APPROVER, "lead", "--seen", seen[1], "--said", "I chose", "--where", "bot"]
        assert run([*command, "--delegated", grant]) == 0, capsys.readouterr()

    return write


def test_a_delegated_answer_beside_a_persons_counts_the_persons_and_shows_both(shop, capsys):
    granting(shop, capsys)
    on(shop, "Bot", under_grant(capsys, shop), start="seeded")
    on(shop, "Alice", lead(capsys), start="seeded")
    merge(shop, "alice", "bot")
    snapshot = load(shop / "entries")
    [kept] = [answer for answer in effective_answers(snapshot) if answer.decision == APPROVER]
    assert snapshot.history.events[kept.id].text("by") == "owner"
    assert agreed(shop).startswith("Alice, agent under delegation ")
    assert "in session bot" in checked(shop, capsys)
    capsys.readouterr()
    assert run(["show", "--view", "readback", str(shop / "entries")]) == 0
    assert "I chose" in capsys.readouterr().out


@pytest.fixture
def cloned(tmp_path, shop):
    """A clone of the shop's main, as a second person has it."""
    origin = tmp_path / "origin.git"
    run_git(shop, "clone", "-q", "--bare", str(shop), str(origin), ambient=os.environ)
    run_git(shop, "remote", "add", "origin", str(origin), ambient=os.environ)
    other = tmp_path / "other"
    run_git(shop, "clone", "-q", str(origin), str(other), ambient=os.environ)
    init_repo(other)
    return other


@pytest.mark.parametrize("chosen", ["lead", "manager"], ids=["same", "different"])
def test_the_look_at_main_tells_of_the_same_answer_and_saves_it(shop, cloned, capsys, chosen):
    as_person(shop, "Alice")
    answered(shop / "entries", capsys, "approver", "lead", said="the lead", name="Alice")
    committed(shop, "Alice")
    run_git(shop, "push", "-q", "origin", "main", ambient=os.environ)
    root = cloned / "entries"
    capsys.readouterr()
    assert run(["review", str(root), "--cards", APPROVER]) == 0
    seen = re.search(r"Display fingerprint: (\w+)", capsys.readouterr().out)
    assert seen is not None
    command = ["answer", str(root), APPROVER, chosen, "--seen", seen[1], "--by", "owner", "--said", "mine", "--name", "Bob"]
    code = run(command)
    shown = "".join(capsys.readouterr())
    assert "main already answered decision/approver: option lead (Alice" in shown, shown
    if chosen == "lead":
        assert code == 0, shown
        assert "the same answer as yours: it counts once after you merge main" in shown, shown
    else:
        assert code == 3 and "nothing saved; fetch and merge main first" in shown, shown


@pytest.mark.parametrize("back", ["mine", "mains"])
def test_the_look_at_main_refuses_the_same_answer_from_a_side_that_answered_twice(shop, cloned, capsys, back):
    root = cloned / "entries"
    if back == "mine":  # said before main had anything, so the look let it through
        answered(root, capsys, "approver", "manager", said="the manager", name="Bob")
    as_person(shop, "Alice")
    for chosen in ("lead", "manager", "lead") if back == "mains" else ("lead",):
        answered(shop / "entries", capsys, "approver", chosen, said=f"now {chosen}", name="Alice")
    committed(shop, "Alice")
    run_git(shop, "push", "-q", "origin", "main", ambient=os.environ)
    capsys.readouterr()
    assert run(["review", str(root), "--cards", APPROVER]) == 0
    seen = re.search(r"Display fingerprint: (\w+)", capsys.readouterr().out)
    assert seen is not None
    command = ["answer", str(root), APPROVER, "lead", "--seen", seen[1], "--by", "owner", "--said", "mine", "--name", "Bob"]
    code = run(command)
    shown = "".join(capsys.readouterr())
    assert code == 3 and "nothing saved; fetch and merge main first" in shown, shown


@pytest.mark.parametrize("values", [(70, 80), (80, 70)], ids=["bob-higher", "alice-higher"])
@pytest.mark.parametrize("into", ["alice", "bob"])
@pytest.mark.parametrize("then", [(), ("lead",), ("manager", "lead")], ids=["once", "confirmed", "switched-back"])
def test_one_answer_over_two_different_values_is_a_clash(shop, capsys, values, into, then):
    for name, value in zip(("Alice", "Bob"), values, strict=True):
        again = [says(capsys, "approver", chosen, f"then {chosen}") for chosen in then]
        on(shop, name, patch(LIMIT, {"value": value}), lead(capsys, f"lead, {name}"), *again)
    merge(shop, into, "bob" if into == "alice" else "alice")
    assert APPROVER in load(shop / "entries").forks
    assert "clash on" in checked(shop, capsys, 1)
    assert "same answer" not in checked(shop, capsys, 1)


@pytest.mark.parametrize("patched", [None, 80], ids=["unpatched", "patched-otherwise"])
def test_the_look_at_main_refuses_the_same_answer_over_another_value(shop, cloned, capsys, patched):
    as_person(shop, "Alice")
    patch(LIMIT, {"value": 70})(shop / "entries")
    answered(shop / "entries", capsys, "approver", "lead", said="the lead", name="Alice")
    committed(shop, "Alice")
    run_git(shop, "push", "-q", "origin", "main", ambient=os.environ)
    root = cloned / "entries"
    if patched:
        patch(LIMIT, {"value": patched})(root)
    capsys.readouterr()
    assert run(["review", str(root), "--cards", APPROVER]) == 0
    seen = re.search(r"Display fingerprint: (\w+)", capsys.readouterr().out)
    assert seen is not None
    command = ["answer", str(root), APPROVER, "lead", "--seen", seen[1], "--by", "owner", "--said", "mine", "--name", "Bob"]
    code = run(command)
    shown = "".join(capsys.readouterr())
    assert code == 3 and "nothing saved; fetch and merge main first" in shown, shown


def test_a_clone_without_the_parent_commits_is_told_nothing(shop, tmp_path, capsys):
    twice(shop, capsys)
    assert TOLD in checked(shop, capsys)
    shallow = tmp_path / "shallow"
    run_git(shop, "clone", "-q", "--depth", "1", f"file://{shop}", str(shallow), ambient=os.environ)
    assert "same answer" not in checked(shallow, capsys)


def twin_card(shop, *, makes: bool) -> str:
    """A card whose `yes` creates an entry, or takes one away; its address."""
    if not makes:
        create(shop / "entries", {SPARE: {"area": "shop", "says": "Spare room.", "value": 1, "unit": "days"}})
    target = QUEUE if makes else SPARE
    change = {"area": "shop", "says": "Queue length.", "value": 3, "unit": "days"} if makes else None
    options = (option("yes", "Yes", {target: change}), option("no", "No"))
    twin = {"kind": "decision", "id": "twin", **card("Change the room?", *options)}
    any_yaml.replace(shop / "entries" / "decision" / "twin.yml", twin)
    committed(shop, "Seed", "a card whose answer makes or takes an entry")
    return target


def settle_on(root, chosen: str) -> None:
    """Settle the open clash, keeping `chosen` on the card."""
    found = clash(root)
    [asked] = [choice for choice in found.choices if choice.target == "decision/twin" and not choice.when]
    [number] = [
        name for name, item in asked.options if isinstance(item.value, dict) and item.value["option"] == chosen and not item.as_before
    ]
    picks = next(picks for picks in paths(found) if picks[asked.id] == number)
    result = settle(root, picks)
    assert result.can_save, result.findings


@pytest.mark.parametrize("disputed", [False, True], ids=["unsettled", "settled"])
@pytest.mark.parametrize("makes", [True, False], ids=["creates", "removes"])
def test_a_creating_or_removing_answer_given_twice_can_be_left_and_taken_again(shop, capsys, makes, disputed):
    target = twin_card(shop, makes=makes)
    on(shop, "Alice", says(capsys, "twin", "yes", "yes"))
    on(shop, "Bob", says(capsys, "twin", "yes", "yes please"))
    merge(shop, "bob", "alice")
    if disputed:  # a third person who saw neither says no, and the owner keeps yes
        on(shop, "Carol", says(capsys, "twin", "no", "no"))
        merge(shop, "carol", "bob")
        settle_on(shop / "entries", "yes")
        committed(shop, "Carol", "settled")
    assert counted(shop, "decision/twin") == ["yes"]

    def there() -> bool:
        return target in load(shop / "entries").entries

    for chosen in ("yes", "no", "yes", "no"):
        answered(shop / "entries", capsys, "twin", chosen, said=f"now {chosen}", name="Dan")  # first a confirmation
        assert counted(shop, "decision/twin") == [chosen]
        # What an option created comes and goes with the answer; what an option removed by `null` stays out.
        assert there() == (makes and chosen == "yes"), chosen
        checked(shop, capsys)
        committed(shop, "Dan", chosen)
