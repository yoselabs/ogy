"""The agreement line: every view that prints a decision's sentence says who agreed, and answers are refused unseen or ungranted."""

import pytest
from tests.review.test_v3_receipts import granted_shop, persist_snapshot, shop
from tests.v3_records import command_answer, files

from ogy.adapters.cli import run
from ogy.effective.agreement import agreement_text
from ogy.review.review_cards import review_cards
from ogy.storage.snapshot import load


def written(tmp_path, snapshot):
    root = tmp_path / "entries"
    persist_snapshot(root, snapshot)
    return root


def test_unanswered_decision_reads_as_proposal_only_in_card_and_show(tmp_path, capsys):
    root = written(tmp_path, shop())
    text = review_cards(load(root), ["decision/policy"]).render()
    assert "  Agreed by: nobody yet (proposal only)\n" in text
    run(["review", str(root), "--cards", "decision/policy"])
    assert "Agreed by: nobody yet (proposal only)" in capsys.readouterr().out


def test_owner_answer_is_named_in_card_and_context(tmp_path, capsys):
    root = written(tmp_path, shop())
    assert command_answer(root, "decision/policy", "three") == 0
    capsys.readouterr()
    assert agreement_text(load(root), "decision/policy") == "ogy-test"
    assert "  Agreed by: ogy-test\n" in review_cards(load(root), ["decision/policy"]).render()


def test_agent_answer_names_its_grant(tmp_path, capsys):
    root = written(tmp_path, granted_shop())
    permission = next(iter(load(root).history.events))
    assert command_answer(root, "decision/policy", "three", by="agent", delegated=permission) == 0
    capsys.readouterr()
    assert agreement_text(load(root), "decision/policy") == f"agent under delegation {permission}"


def test_unseen_answer_is_refused_and_writes_nothing(tmp_path, capsys):
    root = written(tmp_path, shop())
    before = files(root)
    assert command_answer(root, "decision/policy", "three", meaning="0" * 64) == 3
    assert files(root) == before
    assert capsys.readouterr().err


@pytest.mark.parametrize("grant", ["no-such-event", ""])
def test_ungranted_delegated_answer_is_refused(tmp_path, capsys, grant):
    root = written(tmp_path, shop())
    before = files(root)
    arguments = ["answer", str(root), "decision/policy", "three", "--seen", review_cards(load(root), ["decision/policy"]).fingerprint]
    code = run([*arguments, "--said", "Use it.", "--by", "agent", *(["--delegated", grant] if grant else [])])
    assert code == 3
    assert files(root) == before
    assert capsys.readouterr().err


def test_every_view_that_prints_a_decision_names_who_agreed(tmp_path, capsys):
    """Walks show, find, work and the check's work lists: none prints decision/policy without the computed agreement line."""
    root = written(tmp_path, shop())
    proposal_only = "agreed by: nobody yet (proposal only)"
    for argv, needle in (
        (["show", "decision/policy", str(root)], "Agreed by: nobody yet (proposal only)"),
        (["find", str(root), "policy"], proposal_only),
        (["check", str(root)], proposal_only),
    ):
        run(argv)
        assert needle in capsys.readouterr().out, argv
    assert command_answer(root, "decision/policy", "three") == 0
    capsys.readouterr()
    for argv, needle in (
        (["show", "decision/policy", str(root)], "Agreed by: ogy-test"),
        (["find", str(root), "policy"], "current: decision/policy"),
    ):
        run(argv)
        assert needle in capsys.readouterr().out, argv
    run(["find", str(root), "policy"])
    lines = [line for line in capsys.readouterr().out.splitlines() if "current: decision/policy" in line]
    assert lines
    assert all("agreed by: ogy-test" in line for line in lines)
