"""`ogy work` for a person: three types, discover (the why), design (a gap in the description) and build (to implement or
prove), each item under its own type: an entry that owes items of two types shows in both (decision software/cli/decision/work-types)."""

import json
lazy from pathlib import Path

from tests.test_writes import w
from tests.v1_fixtures import REASON

from ogy import cli, ops
from ogy.target import Target
from ogy.workcause import work_type
lazy from ogy.receipts import Work

CAPABILITY = "product/app/capability/lend"
RULE = "product/app/rule/one-loan"
SRC = ["code:app.py#lend"]  # a because to an unanswered decision that does not set the entry is no evidence


def test_work_is_listed_by_type_and_every_item_an_entry_owes_is_shown_under_its_own_type(repo: Path) -> None:
    decision = {
        "address": "product/app/decision/loans",
        "because": [REASON],
        "question": "One loan at a time?",
        "options": {"one": {"label": "One", "decided": "One", "sets": {RULE: {"says": "A member holds one loan at a time."}}}},
        "proposal": {"chose": "one", "why": "simple"},
    }
    capability = {"address": CAPABILITY, "says": "A member borrows a tool.", "because": ["product/app/decision/loans"], "src": SRC}
    _bare_rule(repo, "A member holds one loan at a time.")
    code, lines = w(repo, "put", json.dumps([decision, capability]))
    assert code == cli.OK, lines
    lines = w(repo, "work", "product")[1]
    heads = [line for line in lines if line.split(" (")[0] in ("discover", "design", "build")]
    assert [head.split(" ")[0] for head in heads] == ["discover", "design", "build"], heads
    design, build = lines.index(heads[1]), lines.index(heads[2])
    assert any(line.startswith(f"unrealized: {CAPABILITY}") for line in lines[:design])
    assert any(line.startswith(f"unused: {RULE}") for line in lines[design:build])
    assert any(line.startswith(f"unbuilt: {RULE}") for line in lines[build:])  # unbuilt too: never hidden behind its design row
    assert any(line.startswith("unbuilt: product/app/interface/page") for line in lines[build:])
    flat = ops.run_work(Target(repo), "product").value  # the agents' table keeps every row
    assert {str(item.status) for item in flat if item.address == RULE} == {"unused", "unbuilt"}


def test_a_row_set_by_no_decision_goes_under_the_decision_it_cites(repo: Path) -> None:
    """Decision software/cli/decision/work-cause-reads-because: `because` names the cause when no decision sets the entry."""
    options, proposal = {"yes": {"label": "Yes", "decided": "Yes"}}, {"chose": "yes", "why": "w"}
    decision = {"address": "product/app/decision/loans", "because": [REASON], "question": "Lend?", "options": options, "proposal": proposal}
    capability = {"address": CAPABILITY, "says": "A member borrows a tool.", "because": ["product/app/decision/loans"], "src": SRC}
    code, lines = w(repo, "put", json.dumps([decision, capability]))
    assert code == cli.OK, lines
    lines = w(repo, "work", "product")[1]
    head = next(index for index, line in enumerate(lines) if line.startswith("by product/app/decision/loans"))
    assert lines[head + 1].startswith(f"unrealized: {CAPABILITY}"), lines[head : head + 3]


def test_a_row_is_typed_by_the_direction_of_its_rule(repo: Path) -> None:
    """Decision software/cli/decision/work-types, type-from-rule: a capability with no goal above is the why missing; the same
    capability with no workflow below is design."""
    code, lines = w(repo, "put", json.dumps([{"address": CAPABILITY, "says": "A member borrows a tool.", "src": ["code:app.py#lend"]}]))
    assert code == cli.OK, lines
    types = {(item.status, ops_type) for item, ops_type in _typed(repo) if item.address == CAPABILITY}
    assert types == {("unrealized", "discover"), ("no-workflow", "design"), ("unbuilt", "design")}  # a reason with no line: no baseline yet


def _bare_rule(repo: Path, says: str) -> None:
    """A rule that links to nothing, as the backlog holds them: `put` refuses a new one (decision-stands-alone)."""
    (repo / "docs/kb/product/app/rule").mkdir(parents=True, exist_ok=True)
    (repo / "docs/kb/product/app/rule/one-loan.yml").write_text(f"says: {says}\nsrc: ['code:app.py#lend']\n")


def _typed(repo: Path) -> list[tuple[Work, str]]:
    target = Target(repo)
    snapshot = target.read()[1]
    return [(item, work_type(snapshot, item)) for item in ops.run_work(target, "product").value]


def test_work_comes_in_two_classes_for_a_person_and_an_agent(repo: Path) -> None:
    """Decision product/inspection/decision/work-classes, answered two-classes: knowledge-base work (discover, design) and build
    work, each class over its types; the agents' table names each row's class."""
    _bare_rule(repo, "A member holds one loan at a time.")
    lines = w(repo, "work", "product")[1]
    heads = [line.split(" (")[0] for line in lines if " work (" in line]
    assert heads == ["knowledge base work", "build work"], lines
    table = cli.run(["--repo", str(repo), "--rev", ".", "work", "product"], agent=True)[1][0].splitlines()
    assert table[0].split("\t")[0] == "class"
    rows = {(row.split("\t")[0], row.split("\t")[1]) for row in table[1:] if RULE in row}
    assert rows == {("knowledge base", "unused"), ("build", "unbuilt")}


def test_a_reply_names_the_addresses_it_touched() -> None:
    """Decision product/inspection/decision/next-on-write: the next lines of a reply follow the addresses its lines name."""
    from ogy.nextwork import addresses_in  # noqa: PLC0415

    assert addresses_in(["Q1 b: product/app/decision/fee answered: one", "yes: agreed to (a/b) `x/y`"]) == ["product/app/decision/fee"]
