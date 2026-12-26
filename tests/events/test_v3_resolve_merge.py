"""A merge Git stopped on still opens: an unmerged entry is read from its history, `resolve` writes and stages it, and only the
commit is left to the person (ogy-9x9wu, slice 3 of docs/thoughts/settling-a-clash.md)."""

from __future__ import annotations

import json
import os

import pytest
from git_porcelain import GitError, run_git
from tests.conftest import commit
from tests.events.settling import answered, branch, clash, picked, write
from tests.events.test_v3_base_evidence import create
from tests.events.test_v3_resolve_cases import HOLD, TERM, card, option, patch, says, shop

from ogy.adapters.cli import run
from ogy.storage.snapshot import load

CEILING = "parameter/ceiling"
AS_WRITTEN = ["-c", "user.name=t", "-c", "user.email=t@t"]
__all__ = ["shop"]


def git(repo, *args: str) -> str:
    return run_git(repo, *AS_WRITTEN, *args, ambient=os.environ)


def stopped(repo, *args: str):
    """Run a Git command that must stop on a conflict."""
    with pytest.raises(GitError):
        git(repo, *args)
    assert unmerged(repo)


def apart(repo, alice: list, bob: list, *command: str):
    """Alice and Bob change the base apart; Alice then takes Bob's work and Git stops."""
    branch(repo, "alice", *alice)
    branch(repo, "bob", *bob)
    git(repo, "checkout", "-q", "alice")
    stopped(repo, *(command or ("merge", "--no-edit", "-q", "bob")))
    return repo / "entries"


def status(repo) -> list[str]:
    return git(repo, "status", "--porcelain", "--untracked-files=all").splitlines()


def unmerged(repo) -> list[str]:
    return git(repo, "diff", "--name-only", "--diff-filter=U").split()


def resolve(repo, wants: dict, capsys) -> str:
    """`ogy resolve` with the owner's picks, through the command."""
    root = repo / "entries"
    found = clash(root)
    picks = picked(found, wants)
    choices = [{"choice": name, "option": chosen, "said": "As said."} for name, chosen in picks.items()]
    file = repo / "choices.json"
    file.write_text(json.dumps({"seen": found.fingerprint, "by": "owner", "where": "test", "choices": choices}))
    capsys.readouterr()
    code = run(["resolve", str(root), "--file", str(file), "--repo", str(repo)])
    said = str(capsys.readouterr().out)
    file.unlink()
    assert code == 0, said
    return said


def said_by(args: list[str], capsys) -> tuple[int, str]:
    capsys.readouterr()
    code = run(args)
    written = capsys.readouterr()
    return code, written.out + written.err


def data(root, address: str):
    return load(root).entries[address].data


@pytest.fixture
def refunds(shop):
    """Screen A: a limit a card sets, its history begun."""
    root = shop / "entries"
    create(root, {CEILING: {"area": "shop", "says": "Refund limit.", "value": 50, "unit": "usd"}})
    create(root, {"decision/refund": card(option("low", {CEILING: {"value": 20}}), option("high", {CEILING: {"value": 90}}))})
    write(root, CEILING, {"unit": "eur"})
    commit(shop, "refunds")
    return shop


FACTS = [
    pytest.param(([patch({"value": 9})], [patch({"unit": "nights"})]), HOLD, {"value": 9, "unit": "nights"}, id="r7a-value-against-unit"),
    pytest.param(
        ([patch({"value": 100}, CEILING)], [patch({"says": "The most money one refund may return."}, CEILING)]),
        CEILING,
        {"value": 100, "says": "The most money one refund may return."},
        id="g1-screen-a-amount-against-description",
    ),
    pytest.param(
        ([patch({"facts": {"who": {"says": "Which adopter."}}}, TERM)], [patch({"facts": {"paid": {"says": "Deposit paid."}}}, TERM)]),
        TERM,
        {},
        id="r19b-a-fact-added-by-each",
    ),
]


@pytest.mark.parametrize(("changes", "target", "expected"), FACTS)
def test_lines_git_cannot_merge_both_stand_and_only_the_commit_is_left(refunds, changes, target, expected, capsys):
    root = apart(refunds, *changes)
    file = f"entries/{target}.yml"
    assert unmerged(refunds) == [file]

    code, out = said_by(["check", str(root)], capsys)
    assert code == 1 and f"history fork for {target}" in out, out
    code, out = said_by(["resolve", str(root)], capsys)
    assert code == 1 and "Nobody disagrees" in out, out
    assert "<<<<<<<" in (refunds / file).read_text(), "reading writes nothing"

    out = resolve(refunds, {}, capsys)
    assert "next: git commit" in out, out
    assert not unmerged(refunds)
    assert not [line for line in status(refunds) if line[1] != " "], "everything written is staged"
    assert {name: data(root, target)[name] for name in expected} == expected
    if target == TERM:
        assert {"who", "paid"} <= set(data(root, target)["facts"])
    git(refunds, "commit", "-q", "--no-edit")
    assert said_by(["check", str(root)], capsys)[0] == 0
    assert not status(refunds)


SAME_FIELD = ([patch({"value": 9})], [patch({"value": 8})])


def test_a_disputed_field_is_asked_and_the_persons_own_files_are_left_as_they_were(shop, capsys):
    (shop / "app.py").write_text("code = 1\n")
    (shop / "notes.txt").write_text("one\n")
    commit(shop, "app")
    branch(shop, "alice", *SAME_FIELD[0])
    branch(shop, "bob", *SAME_FIELD[1])
    git(shop, "checkout", "-q", "alice")
    (shop / "notes.txt").write_text("staged by the person\n")
    git(shop, "add", "notes.txt")
    (shop / "notes.txt").write_text("and then edited\n")
    (shop / "scratch.txt").write_text("untracked\n")
    # Git refuses to merge over a staged change, so the person's work is staged after the merge stopped.
    git(shop, "reset", "-q", "notes.txt")
    git(shop, "checkout", "-q", "notes.txt")
    stopped(shop, "merge", "--no-edit", "-q", "bob")
    (shop / "notes.txt").write_text("staged by the person\n")
    git(shop, "add", "notes.txt")
    (shop / "notes.txt").write_text("and then edited\n")
    root = shop / "entries"

    assert said_by(["check", str(root)], capsys)[0] == 1
    assert data_at_head(root, capsys) == 0
    resolve(shop, {f"{HOLD} value": 8}, capsys)
    assert data(root, HOLD)["value"] == 8
    left = status(shop)
    assert "MM notes.txt" in left and "?? scratch.txt" in left, left
    assert not unmerged(shop)


def data_at_head(root, capsys) -> int:
    """`--rev` reads a commit, so the unfinished merge does not reach it."""
    return said_by(["show", HOLD, str(root), "--rev", "HEAD", "--repo", str(root.parent)], capsys)[0]


def test_an_abandoned_merge_leaves_nothing_of_the_settlement_behind(shop, capsys):
    root = apart(shop, [*SAME_FIELD[0], patch({"says": "A."}, TERM)], [*SAME_FIELD[1], patch({"says": "B."}, TERM)])
    before = {name: (shop / "entries" / f"{name}.yml").read_text() for name in (HOLD, TERM)}
    assert len(unmerged(shop)) == 2 and before
    found = clash(root)
    one = next(choice for choice in found.choices)
    file = shop / "choices.json"
    half = [{"choice": one.id, "option": one.options[0][0], "said": "Only this one."}]
    file.write_text(json.dumps({"seen": found.fingerprint, "by": "owner", "where": "test", "choices": half}))
    code, out = said_by(["resolve", str(root), "--file", str(file), "--repo", str(shop)], capsys)
    assert code == 3 and "is missing" in out, out
    file.unlink()
    assert len(unmerged(shop)) == 2, "one question of two writes nothing"

    resolve(shop, {f"{HOLD} value": 8, f"{TERM} says": "A."}, capsys)
    git(shop, "merge", "--abort")
    assert not status(shop)
    assert said_by(["check", str(root)], capsys)[0] == 0


@pytest.mark.parametrize(
    ("command", "next_step"),
    [(("rebase", "-q", "bob"), "git rebase --continue"), (("cherry-pick", "bob"), "git cherry-pick --continue")],
    ids=["rebase", "cherry-pick"],
)
def test_a_stopped_rebase_or_cherry_pick_is_settled_the_same_way(shop, command, next_step, capsys):
    root = apart(shop, *SAME_FIELD, *command)
    assert said_by(["check", str(root)], capsys)[0] == 1
    out = resolve(shop, {f"{HOLD} value": 9}, capsys)
    assert f"next: {next_step}" in out, out
    git(shop, "-c", "core.editor=true", *next_step.split()[1:])
    assert said_by(["check", str(root)], capsys)[0] == 0
    assert data(root, HOLD)["value"] == 9 and not status(shop)


def test_an_unmerged_file_of_the_persons_own_is_named_with_the_commit(shop, capsys):
    (shop / "app.py").write_text("code = 1\n")
    commit(shop, "app")
    change = lambda text: lambda root: (root.parent / "app.py").write_text(text)  # noqa: E731
    apart(shop, [*SAME_FIELD[0], change("code = 2\n")], [*SAME_FIELD[1], change("code = 3\n")])
    out = resolve(shop, {f"{HOLD} value": 9}, capsys)
    assert "fix by hand and git add app.py; then git commit" in out, out
    assert unmerged(shop) == ["app.py"]


def base_yml(text: str):
    return lambda root: (root.parent / "base.yml").write_text(text)


@pytest.mark.parametrize(
    ("alice", "bob", "named"),
    [
        pytest.param(
            [patch({"says": "Clerk A."}, "actor/clerk")],
            [patch({"says": "Clerk B."}, "actor/clerk")],
            "entries/actor/clerk.yml",
            id="an-entry-without-history",
        ),
        pytest.param(
            [base_yml("format: ogy-v3\nconstitution: area/one\n")],
            [base_yml("format: ogy-v3\nconstitution: area/two\n")],
            "base.yml",
            id="base-yml",
        ),
    ],
)
def test_a_file_ogy_cannot_read_from_history_is_named_to_fix_by_hand(shop, alice, bob, named, capsys):
    create(shop / "entries", {"actor/clerk": {"area": "shop", "says": "The clerk.", "nature": "human"}})
    commit(shop, "clerk")
    root = apart(shop, alice, bob)
    held = (shop / named).read_text()
    code, out = said_by(["check", str(root), "--repo", str(shop)], capsys)
    assert code == 3 and "Git left" in out and str(shop / named) in out and "by hand" in out, out
    assert said_by(["resolve", str(root), "--repo", str(shop)], capsys)[0] == 3
    assert (shop / named).read_text() == held


def test_a_conflicted_file_edited_to_hold_something_unrecorded_is_not_written_over(shop, capsys):
    root = apart(shop, *SAME_FIELD)
    file = root / f"{HOLD}.yml"
    held = file.read_text().replace("value: 9", "value: 12345")
    file.write_text(held)
    code, out = said_by(["check", str(root)], capsys)
    assert code == 3 and "its history does not record (value)" in out, out
    assert file.read_text() == held and unmerged(shop)


def test_two_answers_that_set_the_conflicted_field_are_asked_and_either_is_kept(shop, capsys):
    root = apart(shop, [says("hold-policy", "short")], [says("hold-policy", "long")])
    assert said_by(["check", str(root)], capsys)[0] == 1
    resolve(shop, {"decision/hold-policy#answer": "long"}, capsys)
    assert data(root, HOLD)["value"] == 7
    assert answered(root) == {("decision/hold-policy", "long")}
    git(shop, "commit", "-q", "--no-edit")
    assert said_by(["check", str(root)], capsys)[0] == 0 and not status(shop)


def test_an_entry_removed_on_one_side_waits_and_its_file_is_named(shop, capsys):
    """Whole-entry changes are slice 5: the base does not open yet, as after a committed merge."""
    cap = "parameter/cap"
    create(shop / "entries", {cap: {"area": "shop", "says": "Most holds.", "value": 20, "unit": "holds"}})
    create(shop / "entries", {"decision/drop-cap": card(option("drop", {cap: None}), option("keep"))})
    write(shop / "entries", cap, {"value": 21})
    commit(shop, "cap")
    root = apart(shop, [says("drop-cap", "drop")], [patch({"says": "B."}, cap)])
    held = status(shop)
    code, out = said_by(["check", str(root)], capsys)
    assert code == 3 and f"Git left {root / f'{cap}.yml'} unmerged" in out, out
    assert said_by(["resolve", str(root)], capsys)[0] == 3
    assert status(shop) == held
