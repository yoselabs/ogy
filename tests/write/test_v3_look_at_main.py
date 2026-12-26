"""Before an answer is saved, and when a decision is created, ogy looks at the remote's main (ogy-7himn).

The remote is a bare repository on disk and its main branch is named `trunk`, so no name is assumed.
"""

from __future__ import annotations

import json
import os
from typing import TYPE_CHECKING

import pytest
from git_porcelain import run_git
from tests.conftest import IDENTITY, commit, init_repo
from tests.git_spawns import _spawned
from tests.review.test_v3_receipts import persist_snapshot, shop
from tests.v3_records import command_answer, files

from ogy.adapters.cli import run
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import record_data
from ogy.storage.snapshot import load
from ogy.storage.storage import read_baseline
from ogy.write.writer import save_batch

if TYPE_CHECKING:
    from pathlib import Path

    from ogy.entries.model import Value

POLICY = "decision/policy"


def git(where: Path, *args: str) -> str:
    return run_git(where, *IDENTITY, *args, ambient=os.environ).strip()


@pytest.fixture
def two(tmp_path: Path) -> tuple[Path, Path, Path]:
    """The shop published to a bare remote, and two clones of it: `mine` and `theirs`, each as its base directory."""
    remote = tmp_path / "remote.git"
    remote.mkdir()
    git(remote, "init", "-q", "--bare", "-b", "trunk")
    mine = tmp_path / "mine"
    mine.mkdir()
    init_repo(mine, "trunk")
    persist_snapshot(mine / "entries", shop())
    commit(mine, "shop")
    git(mine, "remote", "add", "origin", str(remote))
    git(mine, "push", "-q", "-u", "origin", "trunk")
    git(tmp_path, "clone", "-q", str(remote), str(tmp_path / "theirs"))
    return mine / "entries", tmp_path / "theirs/entries", remote


def publish(root: Path) -> None:
    commit(root.parent, "theirs")
    git(root.parent, "push", "-q", "origin", "trunk")


def refs(root: Path) -> str:
    return git(root.parent, "for-each-ref", "--format=%(refname) %(objectname)")


def test_an_answer_main_already_holds_saves_nothing_and_says_who_answered_what(two, capsys):
    """Given main gained an answer to the same decision, when a person answers, then nothing is saved and ogy shows who
    answered what and asks to fetch and merge. Only the remote-tracking ref moves: no tag, branch or file."""
    mine, theirs, _ = two
    assert command_answer(theirs, POLICY, "three", said="Three days is enough.") == 0
    publish(theirs)
    git(theirs.parent, "tag", "released")
    git(theirs.parent, "push", "-q", "origin", "released")
    before, held = files(mine), refs(mine)
    capsys.readouterr()
    assert command_answer(mine, POLICY, "five") == 3
    said = capsys.readouterr().err
    assert f"trunk already answered {POLICY}: option three, by owner at " in said
    assert "Three days is enough." in said
    assert "nothing saved; fetch and merge trunk first (git fetch origin && git merge origin/trunk)" in said
    assert files(mine) == before
    tip = git(theirs.parent, "rev-parse", "HEAD")
    assert refs(mine) == held.replace(
        f"refs/remotes/origin/trunk {git(mine.parent, 'rev-parse', 'HEAD')}", f"refs/remotes/origin/trunk {tip}"
    )
    assert git(mine.parent, "status", "--porcelain") == ""

    git(mine.parent, "merge", "-q", "origin/trunk")
    assert command_answer(mine, POLICY, "five") == 0
    assert "could not look" not in capsys.readouterr().out


def test_an_unmoved_main_is_not_fetched_and_the_answer_saves(two, capsys, monkeypatch):
    mine, _, _ = two
    spawned = _spawned(monkeypatch)
    assert command_answer(mine, POLICY, "three") == 0
    output = capsys.readouterr().out
    assert "could not look" not in output
    assert "already answered" not in output
    assert [args[0] for args in spawned if args[0] in ("ls-remote", "fetch")] == ["ls-remote"]


@pytest.mark.parametrize(
    ("case", "why"),
    [
        ("unreachable", "origin did not answer"),
        ("no-remote", "no remote"),
        ("no-main", "origin has no main branch"),
        ("no-repository", "not in a Git repository"),
    ],
)
def test_without_a_main_to_look_at_ogy_says_so_in_one_line_and_saves(two, tmp_path, capsys, case, why):
    """Given no network, no remote or no main, when a person answers, then ogy says it could not look and still saves."""
    mine = two[0]
    if case == "unreachable":
        git(mine.parent, "remote", "set-url", "origin", str(tmp_path / "gone.git"))
    elif case == "no-remote":
        git(mine.parent, "remote", "remove", "origin")
    elif case == "no-main":
        git(two[2], "update-ref", "-d", "refs/heads/trunk")
    else:
        mine = tmp_path / "plain/entries"
        persist_snapshot(mine, shop())
    events = len(load(mine).history.events)
    assert command_answer(mine, POLICY, "three") == 0
    output = capsys.readouterr().out
    assert output.count("could not look") == 1
    assert f"could not look at main: {why}; only this copy was checked\n" in output
    assert len(load(mine).history.events) == events + 1


def test_an_answer_main_holds_under_the_decision_new_id_is_found(two, capsys):
    mine, theirs, _ = two
    baseline = read_baseline(theirs)
    move: Value = {
        "members": [{"address": POLICY, "move": {"id": "hold-days"}}],
        "inspection": {"targets": [{"address": POLICY, "seen": fingerprint(record_data(baseline.snapshot.entries[POLICY]))}]},
    }
    assert save_batch(theirs, baseline, move).can_save
    assert command_answer(theirs, "decision/hold-days", "three") == 0
    publish(theirs)
    capsys.readouterr()
    assert command_answer(mine, POLICY, "five") == 3
    assert "trunk already answered decision/hold-days: option three" in capsys.readouterr().err


def test_put_names_a_similar_question_that_only_main_has(two, tmp_path, capsys):
    """Given main has a similar question, when ogy put creates a decision, then ogy names it."""
    mine, theirs, _ = two
    question = "How long does the shop keep a reserved animal waiting?"

    def create(root: Path, identity: str) -> int:
        address = f"decision/{identity}"
        member = {"address": address, "create": {"area": "shop", "says": question, "options": [{"id": "a"}, {"id": "b"}]}}
        batch = tmp_path / f"{identity}.json"
        batch.write_text(json.dumps({"members": [member], "inspection": {"absent": [address]}}))
        return run(["put", str(root), "--file", str(batch)])

    assert create(theirs, "waiting") == 0
    assert create(theirs, "shared") == 0
    publish(theirs)
    capsys.readouterr()
    assert create(mine, "shared") == 0
    output = capsys.readouterr().out
    assert "similar to decision/shared: decision/shared on trunk (100% of the question's main words); say whether" in output
    assert "similar to decision/shared: decision/waiting on trunk (100% of the question's main words)" in output
    assert load(mine).entries["decision/shared"].text("says") == question

    git(mine.parent, "remote", "remove", "origin")
    assert create(mine, "later") == 0
    assert "could not look at main: no remote; only this copy was checked\n" in capsys.readouterr().out
