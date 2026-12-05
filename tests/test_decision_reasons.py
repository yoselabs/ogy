"""A new decision names its reasons (rule software/ontology/rule/decision-names-its-reasons, decision
software/ontology/decision/decision-names-its-reasons, answered required-new): `ogy put` refuses a decision with no `because`,
accepts one that names several reasons, and a decision the base already holds without one is `ogy work` until a reason is linked."""

import json
lazy from pathlib import Path

import pytest
from tests.test_writes import w

from ogy import cli, ops, tracker
from ogy.brief import _why
from ogy.target import Target

NEW = "product/app/decision/new"
OLD = "product/app/decision/old"
PAIN = "product/app/pain/hoarding"
OTHER = "product/app/decision/other"


def decision(address: str, **fields: object) -> dict[str, object]:
    return {"address": address, "question": "Why lend tools?", **fields}


def owed(repo: Path) -> set[str]:
    return {item.address for item in ops.run_work(Target(repo), "product").value if str(item.status) == "no-reason"}


def test_a_put_refuses_a_new_decision_with_no_because_and_writes_nothing(repo: Path) -> None:
    code, lines = w(repo, "put", json.dumps([decision(NEW)]))
    assert code == cli.REFUSED, lines
    assert "a decision names its reasons" in lines[0] and "`because`" in lines[0], lines
    assert not (repo / "docs/kb/product/app/decision/new.yml").exists()


@pytest.mark.parametrize("reasons", [[PAIN], [PAIN, OTHER]])
def test_a_put_accepts_a_decision_naming_one_or_several_reasons(repo: Path, reasons: list[str]) -> None:
    records = [
        {"address": PAIN, "says": "Neighbours each buy a drill."},
        decision(OTHER, because=[PAIN]),
        decision(NEW, because=reasons),
    ]
    code, lines = w(repo, "put", json.dumps(records))
    assert code == cli.OK, lines
    assert NEW not in owed(repo)


def test_a_decision_the_base_holds_without_a_reason_is_work_until_one_is_linked(repo: Path) -> None:
    (repo / "docs/kb/product/app/decision").mkdir(parents=True, exist_ok=True)
    (repo / "docs/kb/product/app/decision/old.yml").write_text("question: Why lend tools?\n")  # the backlog
    assert w(repo, "check")[0] == cli.OK
    assert OLD in owed(repo)
    row = next(item for item in ops.run_work(Target(repo), "product").value if item.address == OLD and str(item.status) == "no-reason")
    assert "`because`" in row.note, row.note  # what clears it
    code, lines = w(repo, "put", json.dumps([{"address": PAIN, "says": "Neighbours each buy a drill."}, decision(OLD, because=[PAIN])]))
    assert code == cli.OK, lines
    assert OLD not in owed(repo)


def test_the_task_why_and_the_work_row_name_the_same_gap(repo: Path) -> None:
    (repo / "docs/kb/product/app/decision").mkdir(parents=True, exist_ok=True)
    (repo / "docs/kb/product/app/decision/old.yml").write_text("question: Why lend tools?\n")
    _, snapshot = Target(repo).read()
    work = [row for row in ops.run_work(Target(repo)).value if row.address == OLD]
    text = {item.key: item.body for item in tracker.items(snapshot, work, {})}[OLD]
    assert f"no reason recorded: {OLD} has no" in text and "`because`" in text, text  # the task's Why
    assert "a decision names its reasons: link one or more principles, decisions or pains in `because`" in text, text  # the row


def test_a_put_on_a_decision_the_base_holds_without_a_reason_is_not_refused(repo: Path) -> None:
    """Only a new write is refused: an edit to a backlog decision leaves it work, as it was."""
    (repo / "docs/kb/product/app/decision").mkdir(parents=True, exist_ok=True)
    (repo / "docs/kb/product/app/decision/old.yml").write_text("question: Why lend tools?\n")
    code, lines = w(repo, "put", json.dumps([decision(OLD, question="Why do we lend tools?")]))
    assert code == cli.OK, lines
    assert OLD in owed(repo)


def test_the_gap_line_and_the_no_reason_row_agree_over_the_real_knowledge_base() -> None:
    """One predicate: every decision whose task text prints the gap line has a `no-reason` row, and the other way round."""
    target = Target(Path(__file__).parent.parent)
    snapshot = target.read()[1]
    rows = {item.address for item in ops.run_work(target).value if str(item.status) == "no-reason" and "/decision/" in str(item.address)}
    gapped = {
        str(entry)
        for entry in snapshot.entries
        if entry.kind == "decision" and any("no reason recorded" in row[3] for row in _why(snapshot, entry))
    }
    assert gapped == {str(a) for a in rows} and len(gapped) > 100
