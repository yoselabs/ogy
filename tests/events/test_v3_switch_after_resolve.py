"""A settled clash leaves the decision as switchable as before: what the set-aside line created does not count (ogy-hsyb3)."""

from __future__ import annotations

from tests.conftest import commit, init_repo
from tests.events.test_v3_merge import merged
from tests.events.test_v3_resolve_answers import fork_tips, option_of, resolve
from tests.write.test_v3_switches import choose, flip, switchable

from ogy.storage.snapshot import load

DECISION = "decision/policy"


def test_after_a_clash_is_settled_the_decision_still_goes_both_ways(tmp_path):
    # Given one person chose b and went back, while another chose b
    init_repo(tmp_path)
    root = switchable(tmp_path, "creates-part")
    commit(tmp_path, "base")

    def chose(*options):
        def write(entries):
            for option in options:
                result = choose(entries, option)
                assert result.can_save, result.findings

        return write

    merged(tmp_path, chose("b", "a"), chose("b"))
    forked = load(root)
    target = max(forked.forks)
    keep = next(key for key in fork_tips(forked, target) if option_of(forked, key) == "a")
    assert resolve(root, target, keep).can_save
    # When the decision is changed back and forth again
    # Then every change saves
    for option in ("a", "b", "a", "b", "b", "a"):
        flip(root, option)
