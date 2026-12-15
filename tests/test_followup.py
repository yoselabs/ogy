"""Decision software/writes/decision/note-follow-up: `ogy answer --note ... --follow <decision>` names the decision a note
promises; `ogy dropped` lists the note until that decision exists, and a move of it keeps the link."""

import asyncio
import json
lazy from pathlib import Path

from tests.v1_fixtures import REASON, seen, write

from ogy import cli
from ogy.mcp_server import build

FEE = "product/app/decision/fee-amount"
LATER = "product/app/decision/fee-for-groups"
SAID = ("--where", "ai:claude/1", "--at", "2026-11-12T10:05:00+01:00", "--decided", "The fee is one euro for now")
OPTIONS = {
    "one": {"label": "One", "decided": "The fee is one.", "sets": {"product/app/quantity/fee": {"is": 1}}},
    "two": {"label": "Two", "decided": "The fee is two.", "sets": {"product/app/quantity/fee": {"is": 2}}},
}
NOTED = f"answer with a note (the owner's hedge or condition): {FEE}"


def w(repo: Path, *argv: str) -> tuple[int, list[str]]:
    return write(repo, "--rev", ".", *argv)


def _asked(repo: Path) -> None:
    record = {
        "address": FEE,
        "because": [REASON],
        "question": "How much is the fee?",
        "options": OPTIONS,
        "proposal": {"chose": "two", "why": "a guess"},
    }
    assert w(repo, "put", json.dumps(record))[0] == cli.OK


def _answer(repo: Path, *extra: str) -> tuple[int, list[str]]:
    return w(repo, "answer", FEE, "one", "--said", "One for now", *SAID, *extra)


def test_a_promised_follow_up_is_listed_until_its_decision_exists_and_after_it_moves(repo: Path) -> None:
    _asked(repo)
    code, lines = _answer(repo, "--note", "groups settled in a separate decision", "--follow", LATER)
    assert code == cli.OK, lines
    assert f"follow: {LATER}" in (repo / f"docs/kb/{FEE}.yml").read_text()
    assert w(repo, "check") == (cli.OK, ["ok"])  # a follow-up not written yet is no dangling link
    assert NOTED in w(repo, "dropped")[1]
    later = {
        "address": LATER,
        "because": [REASON],
        "question": "Do groups pay one fee?",
        "options": {"yes": {"label": "One fee per group", "decided": "Groups pay one fee."}},
    }
    assert w(repo, "put", json.dumps([later, {"address": f"{LATER}/proposal", "chose": "yes", "why": "simple"}]))[0] == cli.OK
    assert NOTED not in w(repo, "dropped")[1]
    area = [{"address": "product/loans/area/loans", "says": "Loans."}]
    assert w(repo, "put", json.dumps(area))[0] == cli.OK
    assert w(repo, "move", LATER, "loans")[0] == cli.OK
    assert "follow: product/loans/decision/fee-for-groups" in (repo / f"docs/kb/{FEE}.yml").read_text()
    assert NOTED not in w(repo, "dropped")[1] and w(repo, "check") == (cli.OK, ["ok"])


def test_a_note_with_no_follow_up_stays_listed(repo: Path) -> None:
    _asked(repo)
    assert _answer(repo, "--note", "for now")[0] == cli.OK
    assert NOTED in w(repo, "dropped")[1]


def test_follow_needs_a_note_and_a_decision_address(repo: Path) -> None:
    _asked(repo)
    code, lines = _answer(repo, "--follow", LATER)
    assert code == cli.REFUSED and "give the --note too" in lines[0], lines
    code, lines = _answer(repo, "--note", "later", "--follow", "product/app/quantity/fee")
    assert code == cli.REFUSED and "is no address of a decision" in lines[0], lines


def test_the_mcp_answer_tool_takes_follow(repo: Path) -> None:
    tools = {tool.name: tool for tool in asyncio.run(build().list_tools())}
    assert "follow" in tools["answer"].parameters["properties"]
    _asked(repo)
    arguments = {"repo": str(repo), "decision": FEE, "option": "one", "seen": seen(repo, FEE)}
    arguments |= {"said": "One for now", "where": "ai:claude/1"}
    extra = {"decided": "The fee is one euro for now", "note": "groups later", "follow": LATER}
    result = asyncio.run(build().call_tool("answer", {**arguments, **extra}))
    assert (result.structured_content or {}).get("exit_code") == cli.OK
    assert f"follow: {LATER}" in (repo / f"docs/kb/{FEE}.yml").read_text()


def test_a_follow_up_may_be_a_decision_of_a_later_layer(repo: Path) -> None:
    _asked(repo)
    later = "software/app/decision/fee-storage"
    assert _answer(repo, "--note", "storage decided later", "--follow", later)[0] == cli.OK
    options = {
        "files": {"label": "Files", "decided": "Kept in files."},
        "database": {"label": "A database", "decided": "Kept in a database."},
    }
    code, lines = w(
        repo,
        "put",
        json.dumps(
            {
                "address": later,
                "because": [REASON],
                "question": "Where is the fee kept?",
                "options": options,
                "proposal": {"chose": "files", "why": "small"},
            }
        ),
    )
    assert code == cli.OK, lines
    assert w(repo, "check") == (cli.OK, ["ok"])
    assert NOTED not in w(repo, "dropped")[1]
