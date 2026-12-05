"""`ogy work` and every write end with one do-now line: the first non-empty class in a fixed order (decision
product/inspection/decision/do-now), the why stopping the agent (why-stops), only the stop exceptions among design waits
(design-waits-in-do-now, stop-exceptions-computed), a hand over at the layer boundary (do-now-layer) and the plain-task exit
(plain-task-do-now)."""

import json
import os
lazy from collections.abc import Callable, Mapping
lazy from pathlib import Path

import pytest
from git_porcelain import run_git
from tests.conftest import REASON, Kb, ogy, write

from ogy import cli, ops
from ogy.donow import STARTER, DoNow, do_now, scope_of
from ogy.model import Finding, Problem
from ogy.receipts import Status, Work

type Make = Callable[[Mapping[str, str | None] | None], Kb]

WHY = "product/app/decision/why-lend"
GOAL = "product/app/goal/lend"
OPEN = "product/app/decision/one-loan"


def _line(lines: list[str]) -> str:
    """The do-now line, which is always the last."""
    assert lines and lines[-1].startswith("do now ("), lines
    return lines[-1]


def _decision(question: str, sets: Mapping[str, object]) -> str:
    """A decision file, unanswered: its proposal takes the one option, which sets `sets`."""
    option = json.dumps({"label": "Yes", "decided": "Yes", "sets": sets})
    return f"question: {question}\noptions:\n  yes: {option}\nproposal: {{chose: yes, why: Simple.}}\n"


def test_an_empty_knowledge_base_asks_for_a_starter_card(tmp_path: Path) -> None:
    run_git(tmp_path, "init", "-q", "-b", "main", ambient=os.environ)
    assert cli.run(["--repo", str(tmp_path), "init", "--land", "main"])[0] == cli.OK
    code, lines = ogy(tmp_path, "--rev", ".", "work")
    assert ogy(tmp_path, "--rev", ".", "check")[0] == cli.OK  # the packaged kind files a user cannot edit fail no check
    assert code == cli.OK and _line(lines) == f"do now (agent): {STARTER}", lines  # every packaged kind file declares how it is tracked


def test_a_finding_heads_the_line(repo: Path) -> None:
    (repo / "docs/kb/product/app/rule").mkdir(parents=True)
    (repo / "docs/kb/product/app/rule/broken.yml").write_text("says: [\n")
    line = _line(ogy(repo, "--rev", ".", "work")[1])
    assert line.startswith("do now (agent): fix bad-yaml on "), line


def test_work_in_a_repository_that_names_no_land_branch_still_ends_with_the_line(repo: Path) -> None:
    (repo / "ogy.yml").write_text("evidence: {code: [.py]}\nproof: [.py]\n")
    code, lines = ogy(repo, "--rev", ".", "work")
    assert code != cli.REFUSED and _line(lines) == f"do now (agent): {STARTER}", lines


def test_an_unanswered_decision_setting_a_goal_stops_the_agent_until_the_owner_answers(repo: Path) -> None:
    sets = {GOAL: {"says": "Members borrow tools.", "because": ["unknown"]}}
    decision = {
        "address": WHY,
        "because": [REASON],
        "question": "Why lend?",
        "options": {"yes": {"label": "Yes", "decided": "Yes", "sets": sets}},
    }
    records = [{**decision, "proposal": {"chose": "yes", "why": "w"}}, {"address": GOAL, **sets[GOAL]}]
    code, lines = write(repo, "--rev", ".", "put", json.dumps(records))
    stop = f"do now (owner): answer {WHY} in ogy review (1 question(s) wait on the why); the agent stops here"
    assert code == cli.OK and _line(lines) == stop, lines  # the write ends with it
    assert _line(ogy(repo, "--rev", ".", "work")[1]) == stop
    said = ("--said", "Yes", "--where", "ai:test/1", "--decided", "Members borrow tools, which is why the tool library lends.")
    code, lines = write(repo, "--rev", ".", "answer", WHY, "yes", *said)
    assert code == cli.OK and _line(lines).startswith("do now (agent): "), lines  # the why answered: the agent goes on


def test_an_ordinary_unanswered_design_decision_only_counts_on_the_side_line(repo: Path) -> None:
    rule = "product/app/rule/one-loan"
    sets = {rule: {"says": "A member holds one loan at a time."}}
    decision = {
        "address": OPEN,
        "because": [REASON],
        "question": "One loan?",
        "options": {"yes": {"label": "Yes", "decided": "Yes", "sets": sets}},
    }
    (repo / "docs/kb/product/app/rule").mkdir(parents=True)
    (repo / "docs/kb/product/app/rule/one-loan.yml").write_text("says: A member holds one loan at a time.\n")  # a bare rule: backlog
    assert write(repo, "--rev", ".", "put", json.dumps([{**decision, "proposal": {"chose": "yes", "why": "w"}}]))[0] == cli.OK
    lines = ogy(repo, "--rev", ".", "work")[1]
    assert lines[-2] == "waiting on the owner, not stopping: 1 decision(s) (ogy review)", lines[-3:]
    assert _line(lines).startswith("do now (agent): "), lines


def test_the_agents_table_carries_the_do_now_after_it(repo: Path) -> None:
    lines = cli.run(["--repo", str(repo), "--rev", ".", "work"], agent=True)[1]
    assert lines[0].startswith("class\tstatus\t") and "do_now:" in lines[-1] and "who: agent" in lines[-1], lines


def test_write_next_lines_put_knowledge_base_work_before_build(repo: Path) -> None:
    (repo / "docs/kb/product/app/rule").mkdir(parents=True, exist_ok=True)  # a bare rule, written before put refused one: backlog
    (repo / "docs/kb/product/app/rule/one-loan.yml").write_text("says: A member holds one loan.\n")
    rule = {"address": "product/app/rule/one-loan", "says": "A member holds one loan at a time.", "src": ["code:app.py#lend"]}
    lines = write(repo, "--rev", ".", "put", json.dumps([rule]))[1]  # a change to a backlog rule is no new gap
    classes = [line.split("(")[1].split(")")[0] for line in lines if line.startswith("  next (")]
    assert classes == ["knowledge base", "build"], lines  # unused, then unbuilt


# The order itself, on small knowledge bases: each class wins over every one after it.

PAINS = "- {id: slow, says: Lending is slow.}\n"
NOTIFY = """\
says: A member is told.
start: ask
steps:
  ask:
    says: The member asks.
    actor: product/app/actor/member
    choices:
      go: {label: Go, then: done, effects: [{do: tell, "on": product/app/actor/member}]}
ends:
  done: {result: success, says: Told.}
"""
LOAN = "says: A loan.\nattributes:\n  fee: {says: The fee., type: money}\n"


def _now(
    make: Make, files: Mapping[str, str | None], work: list[Work], scope: str | None = None, findings: list[Finding] | None = None
) -> DoNow:
    """The do-now of a fresh knowledge base (the good base, a pain and `files`) for the work given."""
    found = make({"product/app/pains.yml": PAINS, **files})
    scoped = [item for item in work if scope is None or ops.owes(item, scope, found.snapshot.ontology)]
    return do_now(found.snapshot, work, scoped, findings or [], scope_of(found.snapshot, scope))


KB_ITEM = Work("product/app/interface/sign-in-page", "unused", "", None, "nothing serves it")
BUILD_ITEM = Work("product/app/workflow/sign-in", Status.UNBUILT, "", None)
SOFTWARE_BUILD = Work("software/app/handler/lend", Status.UNBUILT, "", None)
LATER_ITEM = Work("product/app/workflow/sign-in/step/ask", "unhandled", "", None, "no handler", owed_by="software")


@pytest.mark.parametrize(
    ("sets", "file", "harm"),
    [
        ("product/app/workflow/notify", NOTIFY, "tells an outside party"),
        ("product/app/entity/loan", LOAN, "moves money"),
    ],
)
def test_a_design_decision_whose_build_must_wait_stops_with_the_owner(kb: Make, sets: str, file: str, harm: str) -> None:
    decision = {"product/app/decision/how.yml": _decision("How?", {sets: {"says": "x"}}), f"{sets}.yml": file}
    found = _now(kb, decision, [BUILD_ITEM])
    text = f"answer product/app/decision/how in ogy review: it sets {sets}, which {harm}; build of it waits"
    assert (found.who, found.text) == ("owner", text)


WHY_FILES = {"product/app/decision/why.yml": _decision("Why?", {GOAL: {"says": "g"}}), "product/app/goals.yml": "- {id: lend, says: g}\n"}
HARMFUL = {
    "product/app/decision/how.yml": _decision("How?", {"product/app/workflow/notify": {"says": "A member is told."}}),
    "product/app/workflow/notify.yml": NOTIFY,
}
NOTHING_HEARD = {"product/app/decision/sign-in.yml": None, "product/app/pains.yml": None}
FINDING = [Finding(Problem.BAD_YAML, "product/app/x.yml", "unreadable")]


@pytest.mark.parametrize(
    ("files", "work", "how", "expected"),
    [
        ({**WHY_FILES, **HARMFUL}, [KB_ITEM], (None, FINDING), "fix bad-yaml on product/app/x.yml: unreadable"),
        (NOTHING_HEARD, [KB_ITEM], (None, []), STARTER),
        ({**WHY_FILES, **HARMFUL}, [KB_ITEM], (None, []), "answer product/app/decision/why in ogy review (1 question(s)"),
        (HARMFUL, [KB_ITEM, BUILD_ITEM], (None, []), "unused product/app/interface/sign-in-page: nothing serves it"),
        (HARMFUL, [LATER_ITEM, BUILD_ITEM], ("product", []), "answer product/app/decision/how in ogy review: it sets"),
        ({}, [LATER_ITEM, BUILD_ITEM], ("product", []), "hand over: run ogy work software (1 item(s) it owes)"),
        ({}, [LATER_ITEM, KB_ITEM], ("product", []), "unused product/app/interface/sign-in-page"),
        ({}, [SOFTWARE_BUILD], ("product", []), "hand over: run ogy work software (1 item(s) it owes)"),  # build work counts too
        ({}, [LATER_ITEM, BUILD_ITEM], (None, []), "unhandled product/app/workflow/sign-in/step/ask: no handler"),  # no layer: no hand over
        ({}, [BUILD_ITEM], (None, []), "build product/app/workflow/sign-in: unbuilt"),
        ({}, [], (None, []), "nothing owed; a plain task is done outside ogy"),
    ],
)
def test_each_class_wins_over_the_ones_after_it(
    kb: Make, files: Mapping[str, str | None], work: list[Work], how: tuple[str | None, list[Finding]], expected: str
) -> None:
    """`how`: the command's scope and the findings of `ogy check`."""
    found = _now(kb, files, work, *how)
    assert found.text.startswith(expected), found


@pytest.mark.parametrize(
    "files",
    [
        {"product/app/decision/loans.yml": _decision("One loan?", {"product/app/rule/one": {"says": "One loan."}})},
        {  # a kind's own harm (a capability: authorization) is no row: only the rows' harm stops the build
            "product/app/decision/lend.yml": _decision("Lend?", {"product/app/capability/lend": {"says": "Lend tools."}}),
            "product/app/capabilities.yml": "- {id: lend, says: Lend tools.}\n",
        },
    ],
)
def test_other_unanswered_decisions_ride_on_the_side_line(kb: Make, files: Mapping[str, str | None]) -> None:
    assert _now(kb, files, []) == DoNow("agent", "nothing owed; a plain task is done outside ogy", 1)


def test_a_write_prints_every_item_it_left_owed_then_the_do_now_line(repo: Path) -> None:
    """Decision software/writes/decision/write-prints-all-owed (answered all-touched): a put whose decision sets a quantity, a
    setting and an enum that nothing links to prints all three, not the first; a move prints what the moved entry owes."""
    fee, mode, kinds = "product/app/quantity/late-fee", "software/app/setting/mode", "product/app/enum/tool-kind"
    given = {
        fee: {"says": "The late fee.", "is": 3, "unit": "EUR"},
        mode: {"says": "How loans run.", "name": "LOAN_MODE"},
        kinds: {"says": "Kinds of tool.", "members": ["drill", "saw"]},
    }
    option = {"label": "Yes", "decided": "Late loans pay a fee, set by a mode, per tool kind.", "sets": given}
    decision = {
        "address": "software/app/decision/late-fee",
        "because": [REASON],
        "question": "A late fee?",
        "options": {"yes": option},
        "proposal": {"chose": "yes", "why": "w"},
    }
    code, lines = write(repo, "--rev", ".", "put", json.dumps([decision, *({"address": a, **f} for a, f in given.items())]))
    assert code == cli.OK, lines
    unused = sorted(line.split()[4].rstrip(":") for line in lines if line.startswith("  next (") and " unused " in line)
    assert unused == sorted(given), lines
    assert _line(lines)
    area = {"address": "product/fees/area/fees", "says": "Fees a member pays."}
    assert write(repo, "--rev", ".", "put", json.dumps(area))[0] == cli.OK
    code, lines = ogy(repo, "--rev", ".", "move", fee, "product/fees")
    assert code == cli.OK, lines
    assert any(line.endswith("unused product/fees/quantity/late-fee: a quantity nothing links to") for line in lines), lines
    assert _line(lines)
