"""The card names an explicit ancestor deletion as the cause of the removals under it (ogy-3qnkq)."""

import pytest
from tests.test_v3_switches import LAYOUTS
from tests.test_v3_switches_chain import answer_choice, nested_shop, patch, seed

from ogy.v3.review_cards import review_cards
from ogy.v3.snapshot import load


def lines(root, prefix):
    rendered = review_cards(load(root), ["decision/policy"]).render()
    return [line.strip() for line in rendered.splitlines() if line.strip().startswith(prefix)]


@LAYOUTS
@pytest.mark.parametrize("surface", ["batch", "cli"])
def test_independent_fields_under_an_explicit_ancestor_deletion_are_replaced(tmp_path, layout, surface):
    """Given set, independent chose and heard, reviewing clear (proposal: null) replaces every field under it."""
    root = tmp_path / layout
    snapshot = nested_shop()
    seed(root, snapshot)
    answer_choice(root, "set", surface)
    patch(root, "decision/policy", {"proposal": {"chose": "omit", "heard": "New input."}})
    replaced = lines(root, "replaced: decision/policy.proposal.")
    # The omit option legitimately reverts why to Original.; only removals under the explicit deletion are checked.
    assert not [line for line in lines(root, "reverted: decision/policy.proposal") if line.endswith("-> absent")], replaced
    for field in ("chose", "heard", "why"):
        assert any(f"proposal.{field}:" in line and line.endswith("-> absent") for line in replaced), (field, replaced)


@LAYOUTS
def test_a_genuine_reversion_is_still_reverted(tmp_path, layout):
    """Given set then a switch to omit, the fields the departing choice wrote are reverted, not replaced."""
    root = tmp_path / layout
    snapshot = nested_shop()
    seed(root, snapshot)
    answer_choice(root, "set", "batch")
    reverted = lines(root, "reverted: decision/policy.proposal.why")
    assert reverted, review_cards(load(root), ["decision/policy"]).render()
