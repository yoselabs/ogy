"""After a put, ogy names the entry to write next and the neighbour to cite, read from the kind's `requires` lines; an unfinished
chain stays work, never a finding (decision product/inspection/decision/next-step-after-entry; eval: untested)."""

import json
lazy from pathlib import Path

from tests.v1_fixtures import REASON, ogy, write

from ogy import cli


def put(repo: Path, **fields: object) -> list[str]:
    code, lines = write(repo, "--rev", ".", "put", json.dumps(fields))
    assert code == cli.OK, lines
    return [line for line in lines if line.startswith("  next write:")]


def test_a_pain_with_no_answer_names_a_goal_or_decision_citing_it(repo: Path) -> None:
    found = put(repo, address="product/app/pain/lost-tools", says="Tools get lost.")
    assert found == ["  next write: a goal or decision with because product/app/pain/lost-tools"]


def test_a_goal_with_no_capability_names_the_capability_that_realizes_it(repo: Path) -> None:
    found = put(repo, address="product/app/goal/keep-tools", says="Tools are kept.", because=[REASON])
    assert found == ["  next write: a capability with realizes product/app/goal/keep-tools"]


def test_a_capability_with_no_workflow_names_the_workflow_that_realizes_it(repo: Path) -> None:
    put(repo, address="product/app/goal/keep-tools", says="Tools are kept.", because=[REASON])
    found = put(
        repo,
        address="product/app/capability/track",
        says="Tools are tracked.",
        src=["code:app.py#lend"],
        realizes=["product/app/goal/keep-tools"],
    )
    assert found == ["  next write: a workflow with realizes product/app/capability/track"]


def test_a_decision_with_a_reason_names_nothing_to_write(repo: Path) -> None:
    options = {
        name: {"label": name, "decided": name, "sets": {"product/app/quantity/fee": {"is": number}}}
        for name, number in (("one", 1), ("two", 2))
    }
    found = put(
        repo,
        address="product/app/decision/fee-up",
        question="Raise the fee?",
        because=[REASON],
        options=options,
        proposal={"chose": "two", "why": "A guess."},
    )
    assert found == []


def test_the_line_is_about_the_entries_just_written(repo: Path) -> None:
    put(repo, address="product/app/pain/lost-tools", says="Tools get lost.")
    found = put(repo, address="product/app/pain/late-tools", says="Tools come late.")
    assert found == ["  next write: a goal or decision with because product/app/pain/late-tools"]


def test_an_unfinished_chain_leaves_check_ok(repo: Path) -> None:
    put(repo, address="product/app/pain/lost-tools", says="Tools get lost.")
    put(repo, address="product/app/goal/keep-tools", says="Tools are kept.", because=[REASON])
    assert ogy(repo, "--rev", ".", "check")[0] == cli.OK
