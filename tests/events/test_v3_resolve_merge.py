from __future__ import annotations

import json
import os
import re
from typing import TYPE_CHECKING

import pytest
from git_porcelain import GitError, run_git
from tests.conftest import commit, commit_files
from tests.events.settling import answer, answered, branch, clash, described, picked, write
from tests.events.test_v3_base_evidence import create
from tests.events.test_v3_resolve_cases import CARDS, HOLD, TERM, card, option, patch, says, shop
from tests.repository_images import PreparedRepositories
from tests.write.test_v3_mutations import inspected

from ogy.adapters.cli import run
from ogy.storage.snapshot import load
from ogy.storage.storage import read_baseline
from ogy.write.writer import save_batch

if TYPE_CHECKING:
    from pathlib import Path

CEILING = "parameter/ceiling"
AS_WRITTEN = ["-c", "user.name=t", "-c", "user.email=t@t"]
__all__ = ["shop"]
SETUPS = PreparedRepositories()


def git(repo, *args: str) -> str:
    return run_git(repo, *AS_WRITTEN, *args, ambient=os.environ)


def stopped(repo, *args: str):
    with pytest.raises(GitError):
        git(repo, *args)
    assert unmerged(repo)


def apart(repo, alice: list, bob: list, *command: str):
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
    found = clash(repo / "entries")
    return choose(repo, picked(found, wants), capsys, seen=found.fingerprint)


def choose(repo, picks: dict[str, str], capsys, *, seen: str | None = None) -> str:
    root = repo / "entries"
    seen = clash(root).fingerprint if seen is None else seen
    choices = [{"choice": name, "option": chosen, "said": "As said."} for name, chosen in picks.items()]
    file = repo / "choices.json"
    file.write_text(json.dumps({"seen": seen, "by": "owner", "where": "test", "choices": choices}))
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
def refunds(shop: Path) -> Path:
    def build() -> None:
        root = shop / "entries"
        create(root, {CEILING: {"area": "shop", "says": "Refund limit.", "value": 50, "unit": "usd"}})
        create(root, {"decision/refund": card(option("low", {CEILING: {"value": 20}}), option("high", {CEILING: {"value": 90}}))})
        write(root, CEILING, {"unit": "eur"})
        commit_files(shop, "refunds")

    SETUPS.apply(shop, ("refunds",), build)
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
    assert code == 1 and f"clash on {target}" in out, out
    code, out = said_by(["resolve", str(root)], capsys)
    assert code == 1 and "Nobody disagrees" in out, out
    assert "<<<<<<<" in (refunds / file).read_text(), "reading writes nothing"

    out = resolve(refunds, {}, capsys)
    assert "Next: git commit, then ogy review." in out and "fork" not in out, out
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
    return said_by(["show", HOLD, str(root), "--rev", "HEAD", "--repo", str(root.parent)], capsys)[0]


def test_an_abandoned_merge_leaves_nothing_of_the_settlement_behind(shop, capsys):
    root = apart(shop, [*SAME_FIELD[0], patch({"says": "A."}, TERM)], [*SAME_FIELD[1], patch({"says": "B."}, TERM)])
    before = {name: (shop / "entries" / f"{name}.yml").read_text() for name in (HOLD, TERM)}
    assert len(unmerged(shop)) == 2
    assert before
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
    [
        (("rebase", "-q", "bob"), "git rebase --continue"),
        (("cherry-pick", "bob"), "git cherry-pick --continue"),
    ],
    ids=["rebase", "cherry-pick"],
)
def test_a_stopped_rebase_or_cherry_pick_is_settled_the_same_way(shop, command, next_step, capsys):
    root = apart(shop, *SAME_FIELD, *command)
    assert said_by(["check", str(root)], capsys)[0] == 1
    out = resolve(shop, {f"{HOLD} value": 9}, capsys)
    assert f"Next: {next_step}, then ogy review." in out, out
    git(shop, "-c", "core.editor=true", *next_step.split()[1:])
    assert said_by(["check", str(root)], capsys)[0] == 0
    assert data(root, HOLD)["value"] == 9
    assert not status(shop)


def test_an_unmerged_file_of_the_persons_own_is_named_with_the_commit(shop, capsys):
    (shop / "app.py").write_text("code = 1\n")
    commit(shop, "app")
    change = lambda text: lambda root: (root.parent / "app.py").write_text(text)  # noqa: E731
    apart(shop, [*SAME_FIELD[0], change("code = 2\n")], [*SAME_FIELD[1], change("code = 3\n")])
    out = resolve(shop, {f"{HOLD} value": 9}, capsys)
    assert "Next: fix by hand and git add app.py; then git commit, then ogy review." in out, out
    assert unmerged(shop) == ["app.py"]


def base_yml(text: str):
    return lambda root: (root.parent / "base.yml").write_text(text)


@pytest.mark.parametrize(
    ("alice", "bob", "named"),
    [
        pytest.param(
            [patch({"says": "One way?"}, "decision/deposit")],
            [patch({"says": "Another way?", "options": CARDS["deposit"]["options"][:2]}, "decision/deposit")],
            "entries/decision/deposit.yml",
            id="a-side-took-a-part-away-without-history",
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
    assert file.read_text() == held
    assert unmerged(shop)


def test_two_answers_that_set_the_conflicted_field_are_asked_and_either_is_kept(shop, capsys):
    root = apart(shop, [says("hold-policy", "short")], [says("hold-policy", "long")])
    assert said_by(["check", str(root)], capsys)[0] == 1
    resolve(shop, {"decision/hold-policy#answer": "long"}, capsys)
    assert data(root, HOLD)["value"] == 7
    assert answered(root) == {("decision/hold-policy", "long")}
    git(shop, "commit", "-q", "--no-edit")
    assert said_by(["check", str(root)], capsys)[0] == 0
    assert not status(shop)


def choices_file(repo, wants: dict):
    found = clash(repo / "entries")
    choices = [{"choice": name, "option": chosen, "said": "As said."} for name, chosen in picked(found, wants).items()]
    file = repo / "choices.json"
    file.write_text(json.dumps({"seen": found.fingerprint, "by": "owner", "where": "test", "choices": choices}))
    return ["resolve", str(repo / "entries"), "--file", str(file), "--repo", str(repo)]


def lock_held(repo):
    (repo / ".git" / "index.lock").write_text("")


def events_ignored(repo):
    exclude = repo / ".git" / "info" / "exclude"
    exclude.write_text(exclude.read_text() + "entries/history/events/*\n")


def adding_fails(repo):
    for folder in [repo / ".git" / "objects", *(repo / ".git" / "objects").iterdir()]:
        folder.chmod(0o500)


def removed_obstacles(repo):
    (repo / ".git" / "index.lock").unlink(missing_ok=True)
    exclude = repo / ".git" / "info" / "exclude"
    exclude.write_text(exclude.read_text().replace("entries/history/events/*\n", ""))
    for folder in [repo / ".git" / "objects", *(repo / ".git" / "objects").iterdir()]:
        folder.chmod(0o755)


def held(repo) -> tuple:
    files = {path: path.read_bytes() for path in sorted((repo / "entries").rglob("*.yml"))}
    return files, status(repo)


@pytest.mark.parametrize(
    ("obstacle", "reason"),
    [(lock_held, "index.lock exists"), (events_ignored, "Git ignores"), (adding_fails, "could not be staged, so it was taken back")],
    ids=["index-lock", "ignored-path", "git-add-fails"],
)
def test_a_settlement_that_cannot_be_staged_leaves_nothing_behind(shop, obstacle, reason, capsys):
    root = apart(shop, *SAME_FIELD)
    command = choices_file(shop, {f"{HOLD} value": 8})
    before = held(shop)
    obstacle(shop)
    code, out = said_by(command, capsys)
    assert code == 3 and reason in out, out
    removed_obstacles(shop)
    after = held(shop)
    assert after[0] == before[0]
    assert after[1] == before[1]
    (shop / "choices.json").unlink()
    git(shop, "merge", "--abort")
    assert said_by(["check", str(root)], capsys)[0] == 0
    assert not status(shop)


def test_what_is_written_after_the_settlement_leaves_with_an_abandoned_merge(shop, capsys):
    root = apart(shop, *SAME_FIELD)
    resolve(shop, {f"{HOLD} value": 8}, capsys)
    answer(root, "deposit", "yes")
    write(root, "area/shop", {"says": "Written during the merge."})
    create(root, {"parameter/cap": {"area": "shop", "says": "Most holds.", "value": 20, "unit": "holds"}})
    assert not [line for line in status(shop) if line[1] != " "], status(shop)
    git(shop, "merge", "--abort")
    assert not status(shop)
    assert said_by(["check", str(root)], capsys)[0] == 0


def test_a_write_over_work_an_abort_would_lose_is_refused(shop, capsys):
    branch(shop, "alice", patch({"value": 9}))
    branch(shop, "bob", patch({"says": "B."}, TERM))
    git(shop, "checkout", "-q", "alice")
    root = shop / "entries"
    write(root, "area/shop", {"says": "Not committed yet."})
    git(shop, "merge", "--no-commit", "--no-ff", "-q", "bob")
    before = held(shop)
    with pytest.raises(AssertionError, match="Git has not staged"):
        write(root, "area/shop", {"says": "Written during the merge."})
    assert held(shop) == before
    git(shop, "merge", "--abort")
    assert data(root, "area/shop")["says"] == "Not committed yet."


def test_history_files_a_cancelled_merge_left_behind_are_named_and_not_deleted(shop, capsys):
    root = apart(shop, *SAME_FIELD)
    theirs = set(status(shop))
    resolve(shop, {f"{HOLD} value": 8}, capsys)
    written = [line[3:] for line in status(shop) if line not in theirs and "/history/" in line]
    git(shop, "reset", "-q", "--", *written)
    git(shop, "merge", "--abort")
    left = sorted(shop / line[3:] for line in status(shop))
    assert left
    assert all(line.startswith("?? ") for line in status(shop))
    code, out = said_by(["check", str(root)], capsys)
    first = out.splitlines()[0]
    assert code == 3 and "left from a cancelled merge and can be deleted" in first, out
    named = [path for path in left if str(path) in first]
    assert named
    assert all(path.exists() for path in left)
    for path in named:
        path.unlink()
    assert said_by(["check", str(root)], capsys)[0] == 0


@pytest.mark.parametrize(
    ("command", "operation"), [(("merge", "--no-edit", "-q", "bob"), "merge"), (("rebase", "-q", "bob"), "rebase")], ids=["merge", "rebase"]
)
@pytest.mark.parametrize("keep", [True, False], ids=["keep", "remove"])
def test_an_entry_removed_on_one_side_is_asked_and_either_way_is_staged(shop, command, operation, keep, capsys):
    cap = "parameter/cap"
    create(shop / "entries", {cap: {"area": "shop", "says": "Most holds.", "value": 20, "unit": "holds"}})
    create(shop / "entries", {"decision/drop-cap": card(option("drop", {cap: None}), option("keep"))})
    write(shop / "entries", cap, {"value": 21})
    commit(shop, "cap")
    root = apart(shop, [says("drop-cap", "drop")], [patch({"says": "B."}, cap)], *command)
    assert said_by(["check", str(root)], capsys)[0] == 1

    [first, *_] = clash(root).choices
    [chosen] = [name for name, found in first.options if ("B." in str(described(found))) is keep][:1]
    out = choose(shop, {first.id: chosen}, capsys)

    assert f"Next: git {'commit' if operation == 'merge' else 'rebase --continue'}" in out, out
    assert not unmerged(shop)
    assert not [line for line in status(shop) if line[1] != " "], status(shop)
    assert (cap in load(root).entries) is keep
    assert said_by(["check", str(root)], capsys)[0] == 0


def made(says_text: str):
    cap = {"area": "shop", "says": says_text, "value": 20, "unit": "holds"}
    return lambda root: create(root, {"parameter/cap": cap})


def test_an_entry_both_sides_created_is_said_to_be_so_and_keeping_one_side_works(shop, capsys):
    root = apart(shop, [made("Most holds in a day.")], [made("Most holds at once.")])
    code, out = said_by(["check", str(root)], capsys)
    file = root / "parameter/cap.yml"
    assert code == 3 and "both sides created this entry" in out and "has no history" not in out, out
    assert f"git checkout --ours -- {file}" in out, out
    git(shop, "checkout", "--theirs", "--", str(file))
    git(shop, "add", str(file))
    assert said_by(["check", str(root)], capsys)[0] == 0


def test_an_unmerged_base_yml_is_named_first_and_alone(shop, capsys):
    one, two = (base_yml(f"format: ogy-v3\nconstitution: area/{name}\n") for name in ("one", "two"))
    root = apart(shop, [*SAME_FIELD[0], one], [*SAME_FIELD[1], two])
    code, out = said_by(["check", str(root), "--repo", str(shop)], capsys)
    assert code == 3 and str(shop / "base.yml") in out.splitlines()[0], out
    assert f"{HOLD}.yml" not in out, out
    (shop / "base.yml").write_text("format: ogy-v3\nconstitution: area/one\n")
    git(shop, "add", "base.yml")
    assert "clash" in said_by(["check", str(root), "--repo", str(shop)], capsys)[1]


def test_an_unmerged_history_file_is_named_as_unmerged(shop, capsys):
    event = "entries/history/events/0123456789abcdef0123456789abcdef.yml"
    text = lambda word: lambda root: (root.parent / event).write_text(f"said: {word}\n")  # noqa: E731
    root = apart(shop, [*SAME_FIELD[0], text("one")], [*SAME_FIELD[1], text("two")])
    code, out = said_by(["check", str(root)], capsys)
    assert code == 3 and f"Git left {shop / event} unmerged, a history file" in out.splitlines()[0], out
    assert f"{HOLD}.yml" not in out, out
    assert "`git merge --abort`" in out and "git rm" not in out, out
    git(shop, "merge", "--abort")
    git(shop, "reset", "-q", "--hard", "HEAD~1")
    assert said_by(["check", str(root)], capsys)[0] == 0


def limit_card(shop: Path) -> None:
    def build() -> None:
        made_by = {
            name: {"parameter/cap": {"area": "shop", "says": f"Most holds in a {name}.", "value": count, "unit": "holds"}}
            for name, count in (("day", 20), ("week", 90))
        }
        create(shop / "entries", {"decision/limit": card(option("day", made_by["day"]), option("week", made_by["week"]))})
        commit_files(shop, "limit")

    SETUPS.apply(shop, ("limit-card",), build)


@pytest.mark.parametrize("picked_option", ["a", "b", "c"])
def test_an_entry_two_answers_created_is_asked_and_the_merge_can_be_finished(shop, picked_option, capsys):
    limit_card(shop)
    root = apart(shop, [says("limit", "day")], [says("limit", "week")])
    assert said_by(["resolve", str(root)], capsys)[0] == 1

    choose(shop, {"1": picked_option}, capsys)

    assert not unmerged(shop) and not [line for line in status(shop) if line[1] != " "], status(shop)
    assert ("parameter/cap" in load(root).entries) is (picked_option != "c")
    git(shop, "commit", "-q", "--no-edit")
    assert said_by(["check", str(root)], capsys)[0] == 0
    assert not status(shop)


def test_a_clash_no_merge_holds_open_is_written_and_left_for_the_person_to_add(shop, capsys):
    branch(shop, "alice", *SAME_FIELD[0])
    branch(shop, "bob", *SAME_FIELD[1])
    git(shop, "checkout", "-q", "alice")
    stopped(shop, "merge", "--no-edit", "-q", "bob")
    git(shop, "checkout", "--ours", "--", f"entries/{HOLD}.yml")
    commit(shop, "merged")
    out = resolve(shop, {f"{HOLD} value": 8}, capsys)
    assert "Next: git add the entries and git commit, then ogy review." in out, out
    assert status(shop) and not [line for line in status(shop) if line[0] not in " ?"], status(shop)


def test_a_stopped_revert_says_ogy_cannot_settle_it_and_the_abort_works(shop, capsys):
    write(shop / "entries", HOLD, {"value": 9})
    commit(shop, "nine")
    write(shop / "entries", HOLD, {"value": 8})
    commit(shop, "eight")
    stopped(shop, "revert", "--no-edit", "HEAD~1")
    root = shop / "entries"
    code, out = said_by(["check", str(root)], capsys)
    assert code == 3 and "takes history files away" in out and "`git revert --abort`" in out, out
    git(shop, "revert", "--abort")
    assert said_by(["check", str(root)], capsys)[0] == 0
    assert not status(shop)


DEPOSIT = "decision/deposit"
ASKS = {"Anna": "From what amount is a deposit taken?", "Bob": "Which animals need a deposit?"}


def rewritten_apart(repo: Path, people: tuple[str, str], fields: dict[str, dict[str, object]], *command: str) -> Path:
    def build() -> None:
        for person, start in zip(people, ("main", "main"), strict=True):
            git(repo, "checkout", "-q", "-b", person.lower(), start)
            patch(fields[person], DEPOSIT)(repo / "entries")
            git(repo, "add", "-A")
            git(repo, "commit", "-qm", person, f"--author={person} <{person.lower()}@example.com>")

    SETUPS.apply(repo, ("wordings", *people, json.dumps(fields)), build)
    git(repo, "checkout", "-q", people[0].lower())
    stopped(repo, *(command or ("merge", "--no-edit", "-q", people[1].lower())))
    return repo / "entries"


def earlier_wording(repo: Path, earlier: str) -> None:
    if earlier == "unanswered":
        return

    def build() -> None:
        answer(repo / "entries", "deposit", "yes")
        if earlier == "answered-then-reworded":
            write(repo / "entries", DEPOSIT, {"says": "Which way, then?"})
        commit_files(repo, earlier)

    SETUPS.apply(repo, ("earlier-wording", earlier), build)


@pytest.mark.parametrize("command", [(), ("rebase", "-q"), ("cherry-pick",)], ids=["merge", "rebase", "cherry-pick"])
@pytest.mark.parametrize("people", [("Anna", "Bob"), ("Bob", "Anna")], ids=["anna-first", "bob-first"])
@pytest.mark.parametrize("earlier", ["unanswered", "answered", "answered-then-reworded"])
def test_two_wordings_of_a_question_are_asked_with_who_wrote_each(
    shop: Path, people: tuple[str, str], command: tuple[str, ...], earlier: str, capsys: pytest.CaptureFixture[str]
) -> None:
    earlier_wording(shop, earlier)
    operation = (*command, people[1].lower()) if command else ()
    root = rewritten_apart(shop, people, {name: {"says": text} for name, text in ASKS.items()}, *operation)
    held = (root / f"{DEPOSIT}.yml").read_text()

    code, out = said_by(["check", str(root)], capsys)
    assert code == 1, out
    assert f"clash on {DEPOSIT}" in out, out
    code, out = said_by(["show", HOLD, str(root)], capsys)
    assert code == 0, out
    assert "Hold length" in out, out
    code, out = said_by(["resolve", str(root)], capsys)
    assert code == 1, out
    for person, text in ASKS.items():
        assert re.search(rf'"{re.escape(text)}"\s+{person}, edit,', out), out
    assert (root / f"{DEPOSIT}.yml").read_text() == held, "reading writes nothing"

    resolve(shop, {f"{DEPOSIT} says": ASKS["Bob"]}, capsys)
    assert data(root, DEPOSIT)["says"] == ASKS["Bob"]
    assert not unmerged(shop)
    assert not [line for line in status(shop) if line[1] != " "], "everything written is staged"
    assert said_by(["check", str(root)], capsys)[0] == 0
    write(root, DEPOSIT, {"says": "Written after."})
    assert said_by(["check", str(root)], capsys)[0] == 0


def test_what_only_one_side_changed_stands_beside_the_chosen_wording(shop: Path, capsys: pytest.CaptureFixture[str]) -> None:
    options = [*CARDS["deposit"]["options"], option("monthly")]
    fields: dict[str, dict[str, object]] = {"Anna": {"says": ASKS["Anna"]}, "Bob": {"says": ASKS["Bob"], "options": options}}
    root = rewritten_apart(shop, ("Anna", "Bob"), fields)
    resolve(shop, {f"{DEPOSIT} says": ASKS["Anna"]}, capsys)
    assert data(root, DEPOSIT)["says"] == ASKS["Anna"]
    assert len(load(root).entries[DEPOSIT].options()) == 4
    assert said_by(["check", str(root)], capsys)[0] == 0


@pytest.mark.parametrize("side", ["Anna", "Bob"])
@pytest.mark.parametrize("people", [("Anna", "Bob"), ("Bob", "Anna")], ids=["anna-first", "bob-first"])
def test_text_typed_inside_the_markers_of_an_unrecorded_entry_is_not_written_over(
    shop: Path, people: tuple[str, str], side: str, capsys: pytest.CaptureFixture[str]
) -> None:
    root = rewritten_apart(shop, people, {name: {"says": text} for name, text in ASKS.items()})
    file = root / f"{DEPOSIT}.yml"
    typed = file.read_text().replace(ASKS[side], "Typed by hand?")
    file.write_text(typed)
    code, out = said_by(["check", str(root)], capsys)
    assert code == 3, out
    assert "its history does not record (says)" in out, out
    assert said_by(["resolve", str(root)], capsys)[0] == 3
    assert file.read_text() == typed
    assert unmerged(shop)


@pytest.mark.parametrize("people", [("Anna", "Bob"), ("Bob", "Anna")], ids=["anna-first", "bob-first"])
def test_an_unrecorded_entry_settles_under_diff3_markers_too(
    shop: Path, people: tuple[str, str], capsys: pytest.CaptureFixture[str]
) -> None:
    git(shop, "config", "merge.conflictStyle", "diff3")
    root = rewritten_apart(shop, people, {name: {"says": text} for name, text in ASKS.items()})
    assert "|||||||" in (root / f"{DEPOSIT}.yml").read_text()
    resolve(shop, {f"{DEPOSIT} says": ASKS["Bob"]}, capsys)
    assert data(root, DEPOSIT)["says"] == ASKS["Bob"]
    assert said_by(["check", str(root)], capsys)[0] == 0


def test_two_fields_changed_apart_where_git_stopped_both_stand_without_a_question(shop: Path, capsys: pytest.CaptureFixture[str]) -> None:
    proposal = {"chose": "yes", "why": "Most do.", "heard": "Take one."}
    fields: dict[str, dict[str, object]] = {"Anna": {"because": ["area/shop"]}, "Bob": {"proposal": proposal}}
    root = rewritten_apart(shop, ("Anna", "Bob"), fields)
    resolve(shop, {}, capsys)
    assert data(root, DEPOSIT)["because"] == ["area/shop"]
    assert data(root, DEPOSIT)["proposal"]["chose"] == "yes"
    assert said_by(["check", str(root)], capsys)[0] == 0
    write(root, DEPOSIT, {"says": "Written after."})
    assert said_by(["check", str(root)], capsys)[0] == 0


def test_nothing_else_is_written_while_two_wordings_stand(shop: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = rewritten_apart(shop, ("Anna", "Bob"), {name: {"says": text} for name, text in ASKS.items()})
    before = held(shop)
    baseline = read_baseline(root)
    assert not save_batch(root, baseline, inspected(baseline.snapshot, HOLD, "patch", {"value": 6})).can_save
    assert held(shop) == before
