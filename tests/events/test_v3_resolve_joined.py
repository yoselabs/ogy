"""Clashes that reach each other, settlements that clash, and what a refusal tells the person."""

from __future__ import annotations

import os
from shutil import copytree

import pytest
from git_porcelain import run_git
from tests.conftest import commit
from tests.events.test_v3_base_evidence import create
from tests.events.test_v3_merge import TARGET, answer, base, edit, merged
from tests.events.test_v3_resolve_reopen import CONFIRM, branch, confirm, join, other_value, run_git_ours, says
from tests.write.test_v3_writer import contents

from ogy.adapters.cli import run
from ogy.entries.forks import fork_seen
from ogy.storage.snapshot import load


def resolve(root, target, key, capsys):
    snapshot = load(root)
    seen = fork_seen(target, snapshot.forks[target])
    capsys.readouterr()
    code = run(["resolve", str(root), target, "--keep", key, "--seen", seen, "--said", "Keep it.", "--by", "owner"])
    return code, "".join(capsys.readouterr())


def attempts(root, target, tmp_path, capsys):
    """Each event of the fork of `target`, tried on its own copy of the repository."""
    for number, key in enumerate(load(root).forks[target]):
        copy = tmp_path.parent / f"{tmp_path.name}-{target.split('/')[0]}-{number}"
        copytree(tmp_path, copy)
        yield copy / "entries", key, *resolve(copy / "entries", target, key, capsys)


def test_clashes_that_each_point_at_the_other_settle_together(tmp_path, capsys):
    """A confirmation overruled and settled, then confirmed again by someone who saw neither: neither fork shows the other's events."""
    root = base(tmp_path)
    limit, card = "parameter/limit", "decision/stays"
    create(root, {limit: {"area": "shop", "says": "Limit.", "value": 100, "unit": "usd"}})
    create(root, {card: {"area": "shop", "options": [{"id": "apply", "sets": {limit: {"value": 100}}}, {"id": "omit"}]}})
    edit(root, {"says": "Refund limit."}, target=limit)  # the entry's history starts here, before either answer
    commit(tmp_path, "limit")
    assert not merged(tmp_path, lambda r: answer(r, "stays"), lambda r: edit(r, {"value": 9}, target=limit))
    edit_key = next(key for key in load(root).forks[limit] if load(root).history.events[key].text("operation") == "put")
    assert resolve(root, limit, edit_key, capsys)[0] == 0
    commit(tmp_path, "settled")
    branch(tmp_path, "carol", "main", write=lambda r: answer(r, "stays"))
    join(tmp_path, "alice", "carol")
    forks = load(root).forks
    assert not set(forks[card]) <= set(forks[limit]), forks
    assert not set(forks[limit]) <= set(forks[card]), forks
    for target in (card, limit):
        results = list(attempts(root, target, tmp_path, capsys))
        assert not any("first" in out for *_, out in results), results
        accepted = [(copy, out) for copy, _, code, out in results if code == 0]
        assert accepted, results
        for copy, out in accepted:
            assert not load(copy).forks
            assert load(copy).entries[limit].data["value"] == 100
            assert "went back: parameter/limit value: from 100 to 9 is undone" in out, out


def test_a_refusal_names_the_entry_asked_about_and_the_way_out(tmp_path, capsys):
    root = base(tmp_path)
    assert not merged(tmp_path, confirm, other_value)
    branch(tmp_path, "carol", "main", write=confirm)
    join(tmp_path, "alice", "carol")
    saved = contents(root)
    snapshot = load(root)
    edit_key = next(key for key in snapshot.forks[TARGET] if snapshot.history.events[key].text("operation") == "put")
    code, out = resolve(root, TARGET, edit_key, capsys)
    assert code == 3
    assert f"cannot resolve {TARGET} by keeping {edit_key}" in out, out
    assert CONFIRM in out and "ndo the merge in Git" in out
    assert "responsible:" not in out and "Correct the invalid" not in out
    assert contents(root) == saved


@pytest.mark.parametrize("value", ["A living one.", "Other."])
def test_resolving_between_two_settlements_names_what_it_overturns(tmp_path, value, capsys):
    root = base(tmp_path)
    assert merged(tmp_path, lambda r: answer(r, "says"), other_value)
    run_git_ours(tmp_path)
    run_git(tmp_path, "branch", "-f", "bob", "HEAD", ambient=os.environ)
    found = {load(root).history.events[key].text("operation"): key for key in load(root).forks[TARGET]}
    assert resolve(root, TARGET, found["answer"], capsys)[0] == 0
    commit(tmp_path, "settled one way")
    run_git(tmp_path, "checkout", "-q", "bob", ambient=os.environ)
    assert resolve(root, TARGET, found["put"], capsys)[0] == 0
    commit(tmp_path, "settled the other way")
    join(tmp_path, "alice", "bob")
    before = says(root)
    for copy, _, code, out in attempts(root, TARGET, tmp_path, capsys):
        if code or says(copy) != value:
            continue
        assert "overturned: the earlier settlement" in out, out
        if value == "Other.":
            assert "set aside: the answer apply to decision/says" in out, out
        if before != value or value == "Other.":
            assert "went back: term/animal says:" in out, out
        return
    pytest.fail(f"no settlement leaves {value!r}")
