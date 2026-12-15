"""One work item's brief, `ogy work <address>` (decision software/cli/decision/work-brief, answered work-address): the why above it
walked only up (parents, `because`, `realizes`), never sideways along `then`; the decisions that set it or anything above it;
one hop around it by field; its proof and built state. A layer or an area still lists the work left."""

import json
from typing import TYPE_CHECKING
lazy from pathlib import Path

import pytest
from tests.test_writes import w
from tests.v1_fixtures import SOURCE

from ogy import cli, ops, textwork, tracker
from ogy.receipts import Work
from ogy.target import Target

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.v1_fixtures import Kb

A = "product/app"
PAIN, GOAL, CAP, WF = f"{A}/pain/tools-sit-idle", f"{A}/goal/tools-shared", f"{A}/capability/lend-tools", f"{A}/workflow/lend"
ROW, END, PAGE, WHY = f"{WF}/step/ask/choice/go", f"{WF}/end/lent", f"{A}/interface/lend-page", f"{A}/decision/how-to-lend"


def _chain(repo: Path) -> None:
    cap = {"says": "Members borrow tools.", "realizes": [GOAL]}
    records = [
        {"address": PAIN, "says": "Tools sit idle in sheds."},
        {"address": GOAL, "says": "Neighbours share tools.", "because": [PAIN], "src": [SOURCE]},
        {
            "address": WHY,
            "because": [PAIN],
            "question": "How do members borrow?",
            "options": {"page": {"label": "A page", "decided": "A page", "sets": {CAP: cap}}},
            "proposal": {"chose": "page", "why": "Simplest."},
        },
        {"address": CAP, **cap},
        {
            "address": WF,
            "says": "A member borrows a tool.",
            "src": [SOURCE],
            "realizes": [CAP],
            "start": "ask",
            "steps": {
                "ask": {
                    "says": "The member asks for a tool.",
                    "actor": f"{A}/actor/member",
                    "choices": {"go": {"label": "Borrow", "then": "lent"}},
                }
            },
            "ends": {"lent": {"result": "success", "says": "The tool is lent."}},
        },
        {"address": PAGE, "says": "The lending page.", "form": "web", "serves": [f"{WF}/step/ask"], "src": [SOURCE]},
    ]
    code, lines = w(repo, "put", json.dumps(records))
    assert code == cli.OK, lines


def _parts(lines: list[str]) -> dict[str, list[str]]:
    parts: dict[str, list[str]] = {}
    now = "entry"
    for line in lines:
        if line.endswith(":") and not line.startswith(" "):
            now = line[:-1]
        elif line.strip():
            parts.setdefault(now, []).append(line.strip())
    return parts


def test_the_brief_of_a_row_reads_the_why_above_the_decision_and_one_hop_around(repo: Path) -> None:
    _chain(repo)
    code, lines = w(repo, "work", ROW)
    assert code == cli.FINDINGS, lines  # the row is unbuilt: work is left
    parts = _parts(lines)
    assert parts["entry"][0] == f"brief of {ROW} (choice)"
    assert any(line.startswith(f"unbuilt  {ROW}") for line in parts["work"])
    why = [line.split()[1] for line in parts["why"]]
    assert why == [f"{WF}/step/ask", WF, CAP, GOAL, PAIN]  # nearest first, up only
    assert END not in why  # `then` leads on, not up
    assert parts["decided by"] == [f"decision  {WHY}  How do members borrow?"]
    assert any(line.startswith(f"then  {END}") for line in parts["links out"])
    assert any(line.startswith(f"serves  {PAGE}") for line in parts["linked from"])  # the page serves the row's step
    assert parts["built"] == ["no line"]


def test_an_area_still_lists_the_work_and_a_missing_address_says_what_is_near(repo: Path) -> None:
    _chain(repo)
    code, lines = w(repo, "work", A)
    assert code == cli.FINDINGS and not lines[0].startswith("brief of"), lines
    code, lines = w(repo, "work", f"{A}/capability/lend-tool")
    assert code == cli.NOT_FOUND, lines
    assert CAP in "\n".join(lines)


def test_the_tracker_items_are_the_whole_work_left_keyed_by_address(repo: Path) -> None:
    """Decision software/cli/decision/work-to-tracker: one item per address, with its brief as the body and the sync's label."""
    _chain(repo)
    code, lines = w(repo, "work", "--tracker")
    assert code == cli.FINDINGS, lines
    printed = json.loads("\n".join(lines))
    assert printed["label"] == ""  # this fixture's knowledge base has no `product/inspection/enum/task-label`
    found = {item["key"]: item for item in printed["items"]}
    texts = textwork.TEXT_CHECKS
    left = list(ops.run_work(Target(repo)).value)
    assert set(found) == {row.address for row in left if str(row.status) not in texts} | {
        f"check:{row.status}" for row in left if str(row.status) in texts
    }
    assert ROW in found
    assert found[ROW]["owed"] and found[ROW]["body"].startswith("What it achieves:") and not found[ROW]["labels"]
    assert f"brief of {ROW}" in found[ROW]["body"]  # the full brief follows the head
    assert w(repo, "work", "--tracker", A)[0] == cli.USAGE  # a scoped list would make every other item look gone


def test_text_checks_are_one_item_each_and_an_entry_keeps_its_other_statuses(repo: Path) -> None:
    """Decision product/inspection/decision/text-rows-grouped, answered per-check: a text check is one item listing its entries."""
    _chain(repo)
    _, snapshot = Target(repo).read()
    num, bare = "number in text", "named bare"
    work = [
        Work(CAP, num, "", None, "says holds 5 ms"),
        Work(GOAL, num, "", None, "says holds 7 ms"),
        Work(GOAL, bare, "", None, "says x bare"),
        Work(GOAL, "unbuilt", "", None, "no line"),
        Work(PAIN, bare, "", None, "says y bare"),
    ]
    found = {item.key: item for item in tracker.items(snapshot, work, {})}
    assert set(found) == {f"check:{num}", f"check:{bare}", GOAL}  # PAIN has only a text status: no entry item
    assert found[GOAL].title.startswith("unbuilt: ")
    check = found[f"check:{num}"]
    assert "2 entries" in check.title and num in check.title
    assert f"{CAP}: says holds 5 ms" in check.body and f"{GOAL}: says holds 7 ms" in check.body
    again = tracker.items(snapshot, work, {})
    assert {i.key: (i.title, i.body) for i in again} == {k: (v.title, v.body) for k, v in found.items()}  # stable
    fewer = {i.key: i.body for i in tracker.items(snapshot, work[1:], {})}
    assert fewer[f"check:{num}"] != check.body  # one entry left the list: the item's text differs, so the task is rewritten
    assert tracker.TEXT_CHECKS is textwork.TEXT_CHECKS


SIGN_IN = "product/app/decision/sign-in"
ENUMS = "product/inspection/enums.yml"
LABEL_FILES = {
    "product/inspection/area.yml": "says: What the tracker holds.\n",
    ENUMS: "- {id: task-label, says: The label of the sync's tasks., members: [kb]}\n",
}


def test_every_item_carries_the_label_the_enum_names(kb: Callable[..., Kb]) -> None:
    """Decisions product/inspection/decision/task-labelled (label-kb) and rule task-label-is-a-value: the label is read from the
    enum member, never written in code."""
    snapshot = kb(LABEL_FILES).snapshot
    work = [Work(SIGN_IN, "unbuilt", "", None, "no line")]
    assert tracker.label_of(snapshot) == "kb"
    assert {item.labels for item in tracker.items(snapshot, work, {}, frozenset({SIGN_IN}))} == {("kb",)}
    renamed = kb({ENUMS: LABEL_FILES[ENUMS].replace("[kb]", "[mine]")}).snapshot
    assert {item.labels for item in tracker.items(renamed, work, {})} == {("mine",)}  # a rename changes every item, no code does
    two = kb({ENUMS: LABEL_FILES[ENUMS].replace("[kb]", "[kb, more]")}).snapshot
    with pytest.raises(ValueError, match="exactly one member"):
        tracker.label_of(two)


def test_an_answered_decision_is_an_item_keyed_decision_colon_address_and_done_once_cited(kb: Callable[..., Kb]) -> None:
    """Decision software/cli/decision/decision-items-close (external-ref-key)."""
    snapshot = kb(LABEL_FILES).snapshot
    item = next(i for i in tracker.items(snapshot, [], {}) if i.key == f"decision:{SIGN_IN}")
    assert item.owed and item.title == "Build sign-in: members" and "Members sign in" in item.body
    when = item.body.split("When:")[1].split("--- written")[
        0
    ]  # the head says what the answer was and when (the option's label is no longer printed)
    assert f"{SIGN_IN}  " in when and "(answered 2026-11-12 by human: " in when and "Members sign in" in when
    cited = next(i for i in tracker.items(snapshot, [], {}, frozenset({SIGN_IN})) if i.key == item.key)
    assert cited.owed is False  # a kind file cites it with because: the task closes


def test_a_knowledge_base_without_the_enum_names_no_label(kb: Callable[..., Kb]) -> None:
    assert tracker.label_of(kb().snapshot) == ""


def test_a_tasks_text_opens_with_what_why_how_and_when_then_the_brief(repo: Path) -> None:
    """Decision product/inspection/decision/task-body (what-why-how-when), rule task-text-carries-the-work: what it achieves, why (the
    reasons above it), how (rules and interfaces it touches), when (the decision and its answer's date), then the brief."""
    _chain(repo)
    _, snapshot = Target(repo).read()
    work = [row for row in ops.run_work(Target(repo)).value if row.address == ROW]
    body = {item.key: item.body for item in tracker.items(snapshot, work, {})}[ROW]
    heads = [body.index(f"{head}:") for head in ("What it achieves", "Why", "How", "When")]
    assert heads == sorted(heads) and body.index(f"brief of {ROW}") > heads[-1]
    assert f"  {PAIN.split('/')[2]}  {PAIN}  Tools sit idle in sheds." in body.split("brief of")[0]  # the reason is in the head


def test_a_task_whose_work_is_gone_is_refreshed_without_statuses_proof_or_built_rows(repo: Path) -> None:
    """Rule task-follows-its-work: a held key whose entry stands and whose work is gone comes back not owed, as the entry now
    stands; a key naming no entry, or a decision's or a check's, comes back with nothing."""
    _chain(repo)
    _, snapshot = Target(repo).read()
    got = {
        item.key: item for item in tracker.items(snapshot, [], {}, frozenset(), frozenset({PAIN, "product/app/rule/removed", "check:x"}))
    }
    assert set(got) == {PAIN}
    item = got[PAIN]
    assert not item.owed and item.body.startswith("What it achieves:") and "Tools sit idle in sheds." in item.body
    assert not [line for line in item.body.splitlines() if line.rstrip(":") in ("work", "built", "proof", "marks", "done")]
    assert "no line" not in item.body and "unbuilt" not in item.body
