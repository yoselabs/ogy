"""A settled clash leaves the decision as switchable as before, whether its options create or remove (ogy-hsyb3)."""

from __future__ import annotations

from shutil import copytree

import pytest
from tests.conftest import commit, init_repo
from tests.events.settling import branch, clash, merge, paths, settle, write
from tests.write.test_v3_switches import SHAPES, choose, edit, flip, switchable

from ogy.storage.snapshot import load


def chose(*options):
    def run_choices(entries):
        for option in options:
            result = choose(entries, option)
            assert result.can_save, result.findings

    return run_choices


@pytest.mark.parametrize("shape", ["creates-part", "removes-part"])
def test_after_a_clash_is_settled_the_decision_still_goes_both_ways(tmp_path, shape):
    # Given one person chose b and went back, while another chose b
    repo = tmp_path / "repo"
    repo.mkdir()
    init_repo(repo)
    switchable(repo, shape)
    commit(repo, "base")
    branch(repo, "alice", chose("b", "a"))
    branch(repo, "bob", chose("b"))
    merge(repo, "alice", "bob")
    forked = load(repo / "entries")
    assert forked.forks, forked.errors
    # When every way of settling it is taken, and the decision is then changed back and forth again
    ways = paths(clash(repo / "entries"))
    assert ways
    for number, picks in enumerate(ways):
        copy = copytree(repo, tmp_path / f"way-{number}")
        root = copy / "entries"
        result = settle(root, picks)
        assert result.can_save, (picks, result.findings)
        # Then every change saves
        for option in ("a", "b", "a", "b", "b", "a"):
            flip(root, option)


def settled_every_way(tmp_path, repo, *flips):
    """Each way of settling the merged clash on its own copy, the decision then changed as `flips` says."""
    ways = paths(clash(repo / "entries"))
    assert ways
    for number, picks in enumerate(ways):
        entries = copytree(repo, tmp_path / f"way-{number}") / "entries"
        result = settle(entries, picks)
        assert result.can_save, (picks, result.findings)
        for option in flips:
            flip(entries, option)
        yield entries


def test_after_a_clash_on_an_entry_it_created_is_settled_the_decision_still_goes_both_ways(tmp_path):
    # Given an entry the decision created, which two people then described differently
    repo = tmp_path / "repo"
    repo.mkdir()
    init_repo(repo)
    root = switchable(repo, "creates-entry")
    flip(root, "b")
    commit(repo, "base")
    branch(repo, "alice", lambda entries: write(entries, "parameter/cap", {"says": "Alice's words."}))
    branch(repo, "bob", lambda entries: write(entries, "parameter/cap", {"says": "Bob's words."}))
    merge(repo, "alice", "bob")
    # When every way of settling it is taken
    # Then the decision goes back and forth, taking the entry out and bringing it back
    for entries in settled_every_way(tmp_path, repo, "a", "b", "a", "b", "b", "a"):
        assert "parameter/cap" not in load(entries).entries


def test_after_a_clash_on_a_decision_that_removed_an_entry_is_settled_it_still_changes(tmp_path):
    # Given a decision whose answer removed an entry, which two people then changed differently
    repo = tmp_path / "repo"
    repo.mkdir()
    init_repo(repo)
    root = switchable(repo, "removes-entry")
    first, second = SHAPES["removes-entry"]
    offered = [{"id": "a", "sets": first}, {"id": "b", "sets": second}, {"id": "c", "sets": {"parameter/hold": {"value": 4}}}]
    edit(root, "decision/policy", "options", offered)
    flip(root, "b")
    commit(repo, "base")
    branch(repo, "alice", chose("a"))
    branch(repo, "bob", chose("c"))
    merge(repo, "alice", "bob")
    # When every way of settling it is taken
    # Then the decision still changes, and what it removed stays out
    for entries in settled_every_way(tmp_path, repo, "a", "b", "c", "b", "a"):
        assert "flow/desk" not in load(entries).entries
