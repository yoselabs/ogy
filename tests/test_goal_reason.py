"""A goal owes its reason: a principle it cites with `because`, or an answered decision it cites or that sets it. One with
neither, as a goal read from code starts, is discover work (decision software/ontology/decision/reason-is-owed). A proposal is
never the reason: a goal only an AI's proposal explains stays owed until the owner answers."""

import json
lazy from pathlib import Path

from tests.test_writes import w
from tests.v1_fixtures import REASON

from ogy import cli, ops
from ogy.target import Target

BARE, CITES, SET = "product/app/goal/bare", "product/app/goal/cites", "product/app/goal/set"
WHY = "product/app/decision/why"
PAIN = "product/app/pain/hoarding"
SETS = {PAIN: {"says": "Neighbours each buy a drill."}, SET: {"says": "Neighbours share tools.", "because": [PAIN]}}


def test_a_goal_with_no_reason_is_discover_work_and_one_with_a_reason_is_not(repo: Path) -> None:
    decision = {
        "address": WHY,
        "because": [REASON],
        "question": "Why lend tools?",
        "options": {"share": {"label": "Neighbours share", "decided": "Tools are lent so neighbours share them.", "sets": SETS}},
        "proposal": {"chose": "share", "why": "the pain"},
    }
    records = [
        decision,
        {"address": PAIN, "says": "Neighbours each buy a drill."},
        {"address": SET, "says": "Neighbours share tools.", "because": [PAIN]},
        {"address": BARE, "says": "Tools are found.", "src": ["code:app.py#lend"]},  # read from code: no reason
        {"address": CITES, "says": "Tools come back.", "because": [WHY], "src": ["code:app.py#lend"]},  # unanswered: no evidence
    ]
    code, lines = w(repo, "put", json.dumps(records))
    assert code == cli.OK, lines
    assert _owed(repo) == {BARE, CITES, SET}  # the decision is only proposed: no person gave a reason yet
    lines = w(repo, "work", "product")[1]
    heads = [index for index, line in enumerate(lines) if line.split(" (")[0] in ("discover", "design", "build")]
    assert lines[heads[0]].startswith("discover (")  # the why: discover, the first type
    end = heads[1] if len(heads) > 1 else len(lines)
    assert any(line.startswith(f"no-reason: {BARE}") for line in lines[heads[0] : end])
    code, lines = w(repo, "answer", WHY, "share", "--said", "Yes", "--where", "ai:claude/1", "--decided", "The fee is set as answered")
    assert code == cli.OK, lines
    assert _owed(repo) == {BARE}  # answered: the goal it sets and the goal that cites it have their reason


def _owed(repo: Path) -> set[str]:
    return {item.address for item in ops.run_work(Target(repo), "product").value if str(item.status) == "no-reason"}


def test_an_option_that_sets_a_goal_gives_its_reason_in_the_same_option(repo: Path) -> None:
    """Decision software/writes/decision/goal-reason-in-option (answered in-option): an option that sets a goal without its
    `because` is refused at its put, so the reason is never written after the answer."""
    bare = {SET: {"says": "Neighbours share tools."}}
    option = {"label": "Neighbours share", "decided": "Tools are lent so neighbours share them.", "sets": bare}
    decision: dict[str, object] = {
        "address": WHY,
        "because": [REASON],
        "question": "Why lend tools?",
        "options": {"share": option},
        "proposal": {"chose": "share", "why": "w"},
    }
    code, lines = w(repo, "put", json.dumps([decision, {"address": SET, "says": "Neighbours share tools."}]))
    assert code == cli.REFUSED, lines
    assert f"{WHY}/option/share sets {SET} without its `because`" in " ".join(lines), lines
    unknown = {SET: {"says": "Neighbours share tools.", "because": ["unknown"]}}  # nobody said why: the reason is owed
    decision["options"] = {"share": {**option, "sets": unknown}}
    code, lines = w(repo, "put", json.dumps([decision, {"address": SET, **unknown[SET]}]))
    assert code == cli.OK, lines


def test_an_option_written_before_the_rule_without_its_reason_is_work_not_a_finding(repo: Path) -> None:
    """The backlog: an answered decision is never rewritten by an agent, so its option is work until the owner is asked again."""
    (repo / "docs/kb/product/app/decision").mkdir(parents=True)
    (repo / "docs/kb/product/app/decision/why.yml").write_text(
        "question: Why lend tools?\noptions:\n  share: {label: Neighbours share, sets: {product/app/goal/set: {says: Neighbours share.}}}\n"
        "proposal: {chose: share, why: w}\nanswers: [{chose: share, said: Share, at: '2026-11-12T10:05:00+01:00', where: 'ai:x'}]\n"
    )
    (repo / "docs/kb/product/app/goals.yml").write_text("- {id: set, says: Neighbours share.}\n")
    assert w(repo, "check")[0] == cli.OK
    owed = [item for item in ops.run_work(Target(repo)).value if str(item.status) == "reason outside option"]
    assert [(item.address, item.note.split(" without")[0]) for item in owed] == [(WHY, f"option share sets {SET}")]
