"""The agreement line: every view that prints a decision's sentence says who agreed, and answers are refused unseen or ungranted."""

import pytest
from tests.test_v3_receipts import granted_shop, persist_snapshot, shop
from tests.v3_records import command_answer, files

from ogy.agreement import agreement_text
from ogy.cli import run
from ogy.review_cards import review_cards
from ogy.snapshot import load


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
    assert agreement_text(load(root), "decision/policy") == "owner"
    assert "  Agreed by: owner\n" in review_cards(load(root), ["decision/policy"]).render()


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
    assert capsys.readouterr().out


@pytest.mark.parametrize("grant", ["no-such-event", ""])
def test_ungranted_delegated_answer_is_refused(tmp_path, capsys, grant):
    root = written(tmp_path, shop())
    before = files(root)
    arguments = ["answer", str(root), "decision/policy", "three", "--seen", review_cards(load(root), ["decision/policy"]).fingerprint]
    code = run([*arguments, "--said", "Use it.", "--by", "agent", *(["--delegated", grant] if grant else [])])
    assert code == 3
    assert files(root) == before
    assert capsys.readouterr().out
