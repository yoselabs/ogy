"""The screens `ogy resolve` prints (docs/thoughts/settling-a-clash.md, section 1; ogy-9x9wu slice 2, ogy-bth9b): a person who
knows nothing of ogy's insides chooses from them."""

from __future__ import annotations

import os
import re
from datetime import UTC, datetime, timedelta
from shutil import rmtree

import pytest
from git_porcelain import run_git
from tests.conftest import init_repo
from tests.events.settling import clash, merge, take, write
from tests.events.test_v3_base_evidence import create

from ogy.adapters.cli import run
from ogy.storage.snapshot import load

HOLD = "parameter/hold-length"
LIMIT = "parameter/refund-limit"


def option(name: str, label: str, sets: dict | None = None) -> dict:
    return {"id": name, "label": label, **({"sets": sets} if sets else {})}


def card(says: str, *options: dict) -> dict:
    return {"area": "shop", "says": says, "options": list(options)}


def as_person(repo, name: str):
    run_git(repo, "config", "user.name", name, ambient=os.environ)


def committed(repo, name: str, message: str = "change"):
    run_git(repo, "add", "-A", ambient=os.environ)
    author = {**os.environ, "GIT_AUTHOR_NAME": name}
    run_git(repo, "commit", "-qm", message, "--allow-empty", ambient=author)


@pytest.fixture
def shop(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    init_repo(repo)
    root = repo / "entries"
    create(root, {"area/shop": {"area": "shop", "says": "Animal reservations."}})
    create(root, {HOLD: {"area": "shop", "says": "Hold length.", "value": 5, "unit": "days"}})
    create(root, {LIMIT: {"area": "shop", "says": "Refund limit.", "value": 50, "unit": "usd"}})
    create(
        root,
        {
            "decision/approver": card(
                "Who approves refunds?",
                option("manager", "Manager"),
                option("lead", "Support lead", {LIMIT: {"value": 100}}),
            ),
            "decision/how-long": card(
                "How long should the shop hold an animal?", option("three", "Hold for three days.", {HOLD: {"value": 3}})
            ),
            "decision/which-time": card("Which way for the time?", option("nine", "Hold for nine days.", {HOLD: {"value": 9}})),
        },
    )
    write(root, HOLD, {"says": "Hold length, days."})
    write(root, LIMIT, {"says": "The refund limit."})
    committed(repo, "Seed", "base")
    return repo


def on(repo, name: str, *writes, start: str = "main"):
    """A branch of the person's name with each of their writes, committed as them."""
    run_git(repo, "checkout", "-q", "-b", name.lower(), start, ambient=os.environ)
    as_person(repo, name)
    for item in writes:
        item(repo / "entries")
    committed(repo, name)


def patch(target: str, fields: dict):
    return lambda root: write(root, target, fields)


def says(capsys, decision: str, chosen: str, said: str):
    return lambda root: answered(root, capsys, decision, chosen, said=said)


def answered(root, capsys, decision: str, *arguments: str, said: str, name: str | None = None):
    """An owner's answer as the command records it: the card reviewed, then answered."""
    capsys.readouterr()
    assert run(["review", str(root), "--cards", f"decision/{decision}"]) == 0
    found = re.search(r"Display fingerprint: (\w+)", capsys.readouterr().out)
    assert found
    seen = found[1]
    command = ["answer", str(root), f"decision/{decision}", *arguments, "--seen", seen, "--by", "owner", "--said", said, "--where", "w"]
    name = name or run_git(root.parent, "branch", "--show-current", ambient=os.environ).strip().capitalize()
    assert run([*command, "--name", name]) == 0, capsys.readouterr()


def printed(repo, capsys, *arguments: str, keep_days: bool = False) -> str:
    """The command's screen, with what differs between runs replaced: the day, the time and the fingerprint."""
    capsys.readouterr()
    run(["resolve", str(repo / "entries"), *arguments])
    shown = capsys.readouterr().out
    shown = re.sub(r"\A# snapshot.*\n(\d+ clash(es)?: see check\n)?", "", shown)
    shown = shown if keep_days else re.sub(r"\b\d{1,2} [A-Z][a-z]{2}\b", "DAY", shown)
    shown = re.sub(r"(?<=seen: )\w+", "SEEN", shown)
    return shown.replace(str(repo / "entries"), "KB")


def written(repo, capsys, *picks: tuple[str, str]) -> str:
    choices = "".join(f'  - {{choice: "{number}", option: {name}, said: as told}}\n' for number, name in picks)
    file = repo.parent / "choices.yml"
    file.write_text(f"seen: {clash(repo / 'entries').fingerprint}\nby: owner\nwhere: test\nchoices:\n{choices}")
    return printed(repo, capsys, "--file", str(file), "--name", "Carol")


HOW = """
Nothing is written yet. To write it: ogy resolve KB --file <file>, with this in the file
  seen: SEEN
  by: owner
  where: <session>
  choices:
    - {choice: "1", option: a, said: "<the owner's words>"}   # one line per question answered
"""


def test_two_answers_one_of_which_also_set_a_value(shop, capsys):
    """Screen B."""
    on(shop, "Alice", says(capsys, "approver", "manager", "the manager signs off"))
    on(shop, "Bob", says(capsys, "approver", "lead", "support lead, they are on shift"))
    merge(shop, "bob", "alice")
    assert (
        printed(shop, capsys)
        == """2 answers never met. Nothing else moves until this is settled.

1 of 2. Who approves refunds?
  a. Manager        Alice, DAY: "the manager signs off"
  b. Support lead   Bob, DAY: "support lead, they are on shift"
                    this answer also set the refund limit: 50 -> 100
  c. Neither. The question is open again.
Which one counts?

2 of 2, asked only if 1 is a or c.
"Support lead" no longer counts. It had set the refund limit to 100; before it was 50.
  a. Keep 100   "Who approves refunds?" will be asked again, if 1 is a
  b. Back to 50
"""
        + HOW
    )
    assert (
        written(shop, capsys, ("1", "a"), ("2", "a"))
        == """Settled, 2 choices.
  Who approves refunds? Manager (Alice). Bob's answer stays in the history, not counted.
  Refund limit: 100 usd. The history shows: kept by Carol, taken from Bob's answer "Support lead".
  Open again: "Who approves refunds?" What it rests on changed since Alice answered "Manager".
Next: git add the entries and git commit, then ogy review.
"""
    )


def test_two_questions_set_one_field(shop, capsys):
    """Screen C."""
    on(shop, "Alice", says(capsys, "how-long", "three", "three"))
    on(shop, "Bob", says(capsys, "which-time", "nine", "nine"))
    merge(shop, "alice", "bob")
    assert (
        printed(shop, capsys)
        == """1 of 1. Hold length, in days. It was 5. Two answers set it and never met.
  a. 3   Alice answered "How long should the shop hold an animal?": Hold for three days.
  b. 9   Bob answered "Which way for the time?": Hold for nine days.
  c. 5   as before
The question whose answer loses is open again; with c, both are.
"""
        + HOW
    )
    assert (
        written(shop, capsys, ("1", "a"))
        == """Settled, 1 choice.
  Hold length: 3 days.
  Open again: "Which way for the time?" Bob's answer stays in the history, not counted.
Next: git add the entries and git commit, then ogy review.
"""
    )


def test_three_people_are_one_question_and_another_field_stands(shop, capsys):
    """Screen D."""
    on(shop, "Alice", patch(HOLD, {"value": 3}))
    on(shop, "Bob", patch(HOLD, {"value": 7}))
    on(shop, "Carol", patch(HOLD, {"value": 7}), patch(HOLD, {"says": "How long we hold."}))
    merge(shop, "alice", "bob", "carol")
    assert (
        printed(shop, capsys)
        == """1 of 1. Hold length, in days. It was 5. Three changes never met.
  a. 3   Alice, edit, DAY
  b. 7   Bob and Carol, each alone: Bob DAY, edit; Carol DAY, edit
  c. 5   as before

Both stand:
  Carol changed the hold length, description: "Hold length, days." -> "How long we hold."
"""
        + HOW
    )


def test_an_edit_nobody_committed_is_named_by_its_session_and_time(shop, capsys):
    on(shop, "Alice", patch(HOLD, {"value": 3}))
    on(shop, "Bob", patch(HOLD, {"value": 7}))
    merge(shop, "alice", "bob")
    rmtree(shop / ".git")  # no commit holds an event: nobody is left to name
    init_repo(shop)
    shown = printed(shop, capsys)
    assert re.search(r"a\. 3   someone, edit, DAY \d\d:\d\d\n", shown), shown
    assert "agent in unknown" not in shown and "Alice" not in shown, shown


def test_a_removed_part_reads_removed(shop, capsys):
    on(shop, "Alice", patch(HOLD, {"unit": None}))
    on(shop, "Bob", patch(HOLD, {"unit": "nights"}))
    merge(shop, "alice", "bob")
    shown = printed(shop, capsys)
    assert re.search(r"[ab]\. removed +Alice, (edit|removal), DAY", shown), shown
    assert "nothing" not in shown.split("Nothing is written")[0].replace("Nothing else", ""), shown


def test_a_postponement_without_an_option_says_so_on_every_screen(shop, capsys):
    on(shop, "Alice", says(capsys, "approver", "manager", "the manager"))
    run_git(shop, "checkout", "-q", "-b", "bob", "main", ambient=os.environ)
    as_person(shop, "Bob")
    root = shop / "entries"
    until = f"{(datetime.now(UTC) + timedelta(days=1)):%Y-%m-%d}"
    answered(root, capsys, "approver", "--until", until, said="later")
    committed(shop, "Bob")
    words = f"postponed until {until}T00:00:00+00:00, no option named"
    day = datetime.fromisoformat(until)
    year = "" if day.year == datetime.now(UTC).year else f" {day.year}"
    for arguments in (["show", "--view", "readback"], ["check"], ["find"]):
        capsys.readouterr()
        run([*arguments, str(root), *(["decision/approver"] if arguments == ["find"] else [])])
        shown = capsys.readouterr().out
        assert words.removeprefix("postponed ") in shown and "no option named" in shown, (arguments, shown)
    merge(shop, "bob", "alice")
    shown = printed(shop, capsys, keep_days=True)
    assert f"postponed until {day.day} {day:%b}{year}, no option named" in shown, shown


def test_two_settlements_merged_say_whether_each_answer_counts(shop, capsys):
    """ogy-bth9b: one value stands twice, from the answer and from "as before"; each option says what it does to the answer."""
    on(shop, "Bob", says(capsys, "how-long", "three", "three"))
    on(shop, "Dave", patch(HOLD, {"value": 7}))
    merge(shop, "dave", "bob")
    on(shop, "First", start="dave")
    on(shop, "Second", start="dave")
    run_git(shop, "checkout", "-q", "first", ambient=os.environ)
    take(shop / "entries", {f"{HOLD} value": "as before"})
    committed(shop, "First")
    run_git(shop, "checkout", "-q", "second", ambient=os.environ)
    take(shop / "entries", {f"{HOLD} value": 3})
    committed(shop, "Second")
    merge(shop, "first", "second")
    shown = printed(shop, capsys)
    options = re.findall(r"^  [a-z]\. .*(?:\n {5,}.*)*", shown, re.MULTILINE)
    assert all("counts" in item or "does not count" in item for item in options), shown
    assert len({re.sub(r"^  [a-z]", "", item) for item in options}) == len(options), shown
    assert 'Bob\'s answer "Hold for three days." counts' in shown, shown
    assert '"How long should the shop hold an animal?" is open again' in shown, shown


def test_check_uses_the_screens_words(shop, capsys):
    on(shop, "Alice", patch(HOLD, {"value": 3}))
    on(shop, "Bob", patch(HOLD, {"value": 7}))
    merge(shop, "alice", "bob")
    capsys.readouterr()
    assert run(["check", str(shop / "entries")]) == 1
    shown = capsys.readouterr().out
    assert f"clash on {HOLD}: changes never met; nothing else moves until this is settled with ogy resolve" in shown, shown
    assert "Undo the merge" not in shown and load(shop / "entries").forks


def test_a_clash_ogy_cannot_settle_says_the_way_out_in_git(shop, capsys):
    """The one place for the hint: each answer created an entry, so no side can be dropped yet."""
    limit = {"area": "shop", "says": "Most holds in a day.", "value": 20, "unit": "holds"}
    holds = {"area": "shop", "says": "Most holds in a week.", "value": 90, "unit": "holds"}
    create(
        shop / "entries",
        {
            "decision/limit": card(
                "Which limit?",
                option("day", "Daily", {"parameter/day-cap": limit}),
                option("week", "Weekly", {"parameter/week-cap": holds}),
            )
        },
    )
    committed(shop, "Seed", "a card that creates")
    on(shop, "Alice", says(capsys, "limit", "day", "daily"))
    on(shop, "Bob", says(capsys, "limit", "week", "weekly"))
    merge(shop, "bob", "alice")
    capsys.readouterr()
    assert run(["resolve", str(shop / "entries")]) == 3
    shown = "".join(capsys.readouterr())
    assert "no side can be taken" in shown and "Undo the merge in Git and make the change again on top" in shown, shown
