"""Two branches that changed different fields of one entry merge into one history; the same field stays a fork (ogy-9x9wu base)."""

from __future__ import annotations

import os

import pytest
from git_porcelain import run_git
from tests.conftest import commit, init_repo
from tests.events.test_v3_base_evidence import create
from tests.write.test_v3_mutations import inspected
from tests.write.test_v3_switches import choose

from ogy.adapters.cli import run
from ogy.effective.assignments import effective_answers
from ogy.entries.model import record_data
from ogy.storage.snapshot import load
from ogy.storage.storage import read_baseline
from ogy.write.writer import save_batch

TARGET = "term/animal"


def base(repo):
    """A term with a few fields, and one card per field whose options set it."""
    init_repo(repo)
    root = repo / "entries"
    create(root, {"area/shop": {"area": "shop", "says": "Shop."}})
    create(root, {TARGET: {"area": "shop", "says": "Animal.", "avoid": ["pet"], "facts": {"age": {"says": "Age."}}}})
    cards = {
        "says": {"says": "A living one."},
        "says-too": {"says": "A creature."},
        "says-same": {"says": "Animal."},
        "avoid": {"avoid": ["beast"]},
        "size": {"facts": {"size": {"says": "Size."}}},
    }
    create(
        root,
        {
            f"decision/{name}": {"area": "shop", "options": [{"id": "apply", "sets": {TARGET: patch}}, {"id": "omit"}]}
            for name, patch in cards.items()
        },
    )
    commit(repo, "base")
    return root


def answer(root, card):
    result = choose(root, "apply", decision=f"decision/{card}")
    assert result.can_save, result.findings


def edit(root, fields, target=TARGET):
    baseline = read_baseline(root)
    result = save_batch(root, baseline, inspected(baseline.snapshot, target, "patch", fields))
    assert result.can_save, result.findings


def merged(repo, alice, bob) -> list[str]:
    """Run each side's writes on its own branch and merge Bob's into Alice's; the conflicted files Git leaves."""
    for name, write in (("alice", alice), ("bob", bob)):
        run_git(repo, "checkout", "-q", "-b", name, "main", ambient=os.environ)
        write(repo / "entries")
        commit(repo, name)
    run_git(repo, "checkout", "-q", "alice", ambient=os.environ)
    try:
        run_git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "--no-edit", "-q", "bob", ambient=os.environ)
    except Exception:  # noqa: BLE001 - git reports a conflict as a failed command
        return run_git(repo, "diff", "--name-only", "--diff-filter=U", ambient=os.environ).split()
    return []


BOTH_STAND = {
    "two answers": (lambda root: answer(root, "says"), lambda root: answer(root, "avoid")),
    "answer and edit": (lambda root: answer(root, "says"), lambda root: edit(root, {"facts": {"size": {"says": "Size."}}})),
    "two edits": (lambda root: edit(root, {"says": "A living one."}), lambda root: edit(root, {"facts": {"size": {"says": "Size."}}})),
    "two writes and one": (
        lambda root: (answer(root, "says"), edit(root, {"avoid": ["beast"]})),
        lambda root: answer(root, "size"),
    ),
}


@pytest.mark.parametrize("case", BOTH_STAND)
def test_different_fields_both_stand_and_the_next_write_joins_them(tmp_path, case, capsys):
    root = base(tmp_path)
    alice, bob = BOTH_STAND[case]
    assert not merged(tmp_path, alice, bob)
    snapshot = load(root)
    assert not snapshot.errors
    assert not snapshot.forks
    for side in ("alice", "bob"):
        theirs = load(root, revision=side, repository=tmp_path)
        assert {a.id for a in effective_answers(theirs)} <= {a.id for a in effective_answers(snapshot)}
    assert run(["check", str(root)]) == 0, capsys.readouterr().out
    assert run(["show", TARGET, str(root)]) == 0
    capsys.readouterr()

    edit(root, {"facts": {"age": {"says": "Age in years."}}})
    joined = load(root)
    assert not joined.errors
    assert not joined.forks
    assert run(["check", str(root)]) == 0, capsys.readouterr().out
    last = max(joined.history.events.values(), key=lambda event: event.text("at"))
    assert len([edge for edge in last.records("follows") if edge.text("target") == TARGET]) == 2


def test_three_branches_of_different_fields_all_stand(tmp_path):
    root = base(tmp_path)
    assert not merged(tmp_path, lambda r: answer(r, "says"), lambda r: answer(r, "avoid"))
    run_git(tmp_path, "checkout", "-q", "-b", "carol", "main", ambient=os.environ)
    answer(root, "size")
    commit(tmp_path, "carol")
    run_git(tmp_path, "checkout", "-q", "alice", ambient=os.environ)
    run_git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "--no-edit", "-q", "carol", ambient=os.environ)
    snapshot = load(root)
    assert not snapshot.errors
    assert not snapshot.forks
    assert len(effective_answers(snapshot)) == 3
    edit(root, {"facts": {"age": {"says": "Age in years."}}})
    joined = load(root)
    assert not joined.errors
    assert not joined.forks


@pytest.mark.parametrize(
    "case",
    [
        (lambda root: edit(root, {"says": "Same."}), lambda root: edit(root, {"says": "Same."})),
        (lambda root: edit(root, {"says": "One."}), lambda root: edit(root, {"says": "Other."})),
        (lambda root: edit(root, {"facts": None}), lambda root: edit(root, {"facts": {"size": {"says": "Size."}}})),
        (lambda root: answer(root, "says"), lambda root: answer(root, "says-too")),
        (lambda root: answer(root, "says"), lambda root: answer(root, "says")),
    ],
    ids=["same value", "two values", "removed around", "two cards one field", "one card twice"],
)
def test_the_same_field_stays_a_named_fork(tmp_path, case, capsys):
    root = base(tmp_path)
    if conflicted := merged(tmp_path, *case):
        assert all(path.startswith("entries/") for path in conflicted)
        return
    snapshot = load(root)
    assert not snapshot.errors
    assert snapshot.forks
    assert run(["check", str(root)]) == 1
    assert "history fork for" in capsys.readouterr().out


def test_a_merged_file_that_dropped_one_change_is_a_fork(tmp_path):
    root = base(tmp_path)
    assert not merged(tmp_path, lambda r: answer(r, "says"), lambda r: answer(r, "avoid"))
    path = root / "term/animal.yml"
    theirs = run_git(tmp_path, "show", "bob:entries/term/animal.yml", ambient=os.environ)
    path.write_text(theirs)
    assert TARGET in load(root).forks
    assert record_data(load(root).entries[TARGET])["avoid"] == ["beast"]


@pytest.mark.parametrize(
    "change",
    [
        lambda root: edit(root, {"facts": {"age": {"says": "Years."}}}),
        lambda root: edit(
            root, {"options": [{"id": "apply", "sets": {TARGET: {"says": "Changed."}}}, {"id": "omit"}]}, target="decision/says"
        ),
    ],
    ids=["reviewed entry", "answered option"],
)
def test_an_answer_whose_reviewed_side_the_other_branch_changed_comes_back(tmp_path, change, capsys):
    root = base(tmp_path)
    assert not merged(tmp_path, lambda r: answer(r, "says"), change)
    assert not load(root).forks
    assert run(["review", str(root)]) == 0
    assert "Reopened" in capsys.readouterr().out
    assert run(["check", str(root)]) == 0
    assert "decision/says#reopened" in capsys.readouterr().out


@pytest.mark.parametrize(
    "case",
    [
        (lambda root: answer(root, "says-same"), lambda root: answer(root, "says-too")),
        (lambda root: answer(root, "says-same"), lambda root: edit(root, {"says": "Edited."})),
    ],
    ids=["against a card", "against an edit"],
)
def test_a_confirmation_the_other_branch_overruled_is_a_fork(tmp_path, case, capsys):
    root = base(tmp_path)
    assert not merged(tmp_path, *case)
    assert not load(root).errors
    assert TARGET in load(root).forks
    assert run(["check", str(root)]) == 1
    assert "history fork for" in capsys.readouterr().out


def test_a_confirmation_overruled_on_an_entry_with_history_is_a_fork(tmp_path):
    root = base(tmp_path)
    edit(root, {"avoid": ["beast"]})
    commit(tmp_path, "history")
    assert not merged(tmp_path, lambda r: answer(r, "says-same"), lambda r: answer(r, "says-too"))
    assert TARGET in load(root).forks


def test_answers_after_a_merge_join_it_and_switch_on_a_merged_card(tmp_path):
    root = base(tmp_path)
    assert not merged(tmp_path, lambda r: answer(r, "says"), lambda r: answer(r, "avoid"))
    answer(root, "size")
    choose_result = choose(root, "omit", decision="decision/says")
    assert choose_result.can_save, choose_result.findings
    joined = load(root)
    assert not joined.errors
    assert not joined.forks
    assert record_data(joined.entries[TARGET])["avoid"] == ["beast"]


def test_a_removed_part_merges_with_another_field_and_stays_removed(tmp_path):
    root = base(tmp_path)
    assert not merged(tmp_path, lambda r: edit(r, {"facts": {"age": None}}), lambda r: edit(r, {"says": "Edited."}))
    assert not load(root).forks
    assert not load(root).errors
    baseline = read_baseline(root)
    again = inspected(baseline.snapshot, TARGET, "patch", {"facts": {"age": {"says": "Age."}}})
    assert not save_batch(root, baseline, again).can_save


def test_a_removed_part_put_back_by_hand_in_the_merged_file_is_refused(tmp_path):
    root = base(tmp_path)
    assert not merged(tmp_path, lambda r: edit(r, {"facts": {"age": None}}), lambda r: edit(r, {"says": "Edited."}))
    path = root / "term/animal.yml"
    theirs = run_git(tmp_path, "show", "bob:entries/term/animal.yml", ambient=os.environ)
    path.write_text(theirs)
    assert load(root).errors or TARGET in load(root).forks
