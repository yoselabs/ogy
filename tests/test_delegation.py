"""Decision product/review/decision/delegation-is-checked: `ogy answer --delegated <d>` passes only when the option the person
chose in d names, in `delegates`, the decision answered or its area; a delegation with no scope is work, never a finding."""

import json
lazy from pathlib import Path

from tests.v1_fixtures import REASON, seen, write

from ogy import cli

FEE = "product/app/decision/fee-amount"
DELEGATION = "product/app/decision/fees-delegated"
SAID = ("--where", "ai:claude/1", "--at", "2026-11-12T10:05:00+01:00", "--decided", "The fee is set as answered")
OPTIONS = {
    "one": {"label": "One", "decided": "The fee is one.", "sets": {"product/app/quantity/fee": {"is": 1}}},
    "two": {"label": "Two", "decided": "The fee is two.", "sets": {"product/app/quantity/fee": {"is": 2}}},
}


def w(repo: Path, *argv: str) -> tuple[int, list[str]]:
    return write(repo, "--rev", ".", *argv)


def _delegated(repo: Path, scope: list[str] | None) -> None:
    """A fee question, and a delegation the owner answered: an agent decides fees, over `scope` (None: no scope named)."""
    agent = {"label": "The agent decides fees", "decided": "The agent decides fees.", **({"delegates": scope} if scope is not None else {})}
    records = [
        {
            "address": FEE,
            "because": [REASON],
            "question": "How much is the fee?",
            "options": OPTIONS,
            "proposal": {"chose": "two", "why": "a guess"},
        },
        {
            "address": DELEGATION,
            "because": [REASON],
            "question": "Who decides fees?",
            "options": {"agent": agent},
            "proposal": {"chose": "agent", "why": "asked"},
        },
    ]
    code, lines = w(repo, "put", json.dumps(records))
    assert code == cli.OK, lines
    assert w(repo, "answer", DELEGATION, "agent", "--said", "Decide fees for me", *SAID)[0] == cli.OK


def _agent_answers(repo: Path) -> tuple[int, list[str]]:
    return w(repo, "answer", FEE, "one", "--said", "One is enough", *SAID, "--delegated", DELEGATION)


def test_a_delegation_that_names_no_scope_is_work_and_refuses_an_agent(repo: Path) -> None:
    _delegated(repo, None)
    code, lines = _agent_answers(repo)
    assert code == cli.REFUSED and f"{DELEGATION} names no scope" in lines[0], lines
    assert w(repo, "check") == (cli.OK, ["ok"])  # never a finding
    assert w(repo, "answer", FEE, "two", "--said", "Two then", *SAID, "--delegated", DELEGATION)[0] == cli.REFUSED
    assert not any(line.startswith("unscoped") for line in w(repo, "work")[1])  # no answer rests on it yet
    backlog = (
        f"answers:\n- {{chose: two, said: Two then, at: '2026-11-12T10:06:00+01:00', where: 'ai:claude/1', delegated: {DELEGATION}}}\n"
    )
    with (repo / f"docs/kb/{FEE}.yml").open("a") as file:  # an agent's answer from before the scope existed
        file.write(backlog)
    assert w(repo, "check") == (cli.OK, ["ok"])
    work = w(repo, "work")[1]
    assert any(line.startswith(f"unscoped: {DELEGATION}") and "1 delegated answer rests" in line for line in work), work


def test_an_agent_answers_only_what_the_delegation_covers(repo: Path) -> None:
    _delegated(repo, [DELEGATION])
    code, lines = _agent_answers(repo)
    assert code == cli.REFUSED and f"{FEE} is none of them" in lines[0], lines


def test_a_delegation_over_an_area_covers_its_decisions(repo: Path) -> None:
    _delegated(repo, ["product/app/area/app"])
    code, lines = _agent_answers(repo)
    assert code == cli.OK, lines
    assert not any(line.startswith("unscoped") for line in w(repo, "work")[1])
    assert w(repo, "check") == (cli.OK, ["ok"])


def test_a_product_delegation_may_scope_a_software_area(repo: Path) -> None:
    """A scope is bookkeeping, not a requirement link: it may name a later layer (no layer-direction)."""
    _delegated(repo, ["software/app/area/app"])
    store = "software/app/decision/store"
    options = {
        "files": {"label": "Files", "decided": "Kept in files."},
        "database": {"label": "A database", "decided": "Kept in a database."},
    }
    assert (
        w(
            repo,
            "put",
            json.dumps(
                {
                    "address": store,
                    "because": [REASON],
                    "question": "Where are loans kept?",
                    "options": options,
                    "proposal": {"chose": "files", "why": "small"},
                }
            ),
        )[0]
        == cli.OK
    )
    assert w(repo, "check") == (cli.OK, ["ok"])
    code, lines = w(repo, "answer", store, "files", "--said", "Files will do", *SAID, "--delegated", DELEGATION)
    assert code == cli.OK, lines
    assert _agent_answers(repo)[0] == cli.REFUSED  # product/app is not in the scope


def test_a_review_card_prints_what_each_option_lets_the_agent_answer(repo: Path) -> None:
    """Decision product/review/decision/card-prints-delegates: two options that set nothing and differ only in `delegates` read
    apart on the card; an option that names none prints no such line."""
    agent = {"label": "The agent decides fees", "decided": "The agent decides fees.", "delegates": [FEE, "product/app/area/app"]}
    owner = {"label": "The owner decides fees", "decided": "The owner decides fees."}
    asked = {"agent": agent, "owner": owner}
    records = [
        {
            "address": FEE,
            "because": [REASON],
            "question": "How much is the fee?",
            "options": OPTIONS,
            "proposal": {"chose": "two", "why": "a guess"},
        },
        {
            "address": DELEGATION,
            "because": [REASON],
            "question": "Who decides fees?",
            "options": asked,
            "proposal": {"chose": "agent", "why": "asked"},
        },
    ]
    assert w(repo, "put", json.dumps(records))[0] == cli.OK
    code, lines = w(repo, "review", "--all")
    assert code == cli.OK, lines
    start = next(index for index, line in enumerate(lines) if line.endswith(DELEGATION))
    card = lines[start : next(index for index in range(start + 1, len(lines)) if not lines[index].startswith("   "))]
    agent_at = next(index for index, line in enumerate(card) if "The agent decides fees" in line)
    assert card[agent_at + 1] == f"      then the agent may answer for you: {FEE}, product/app/area/app", card
    owner_at = next(index for index, line in enumerate(card) if "The owner decides fees" in line)
    assert not card[owner_at + 1].startswith("      then"), card


def test_a_card_asked_again_shows_a_widened_delegation(repo: Path) -> None:
    """Decision product/review/decision/re-ask-card-shows-drops: a new option that widens the delegation in force says what it
    adds; one that narrows it would say what it drops."""
    _delegated(repo, [FEE])
    wider = {
        "label": "The agent decides fees",
        "decided": "The agent decides fees and the app.",
        "delegates": [FEE, "product/app/area/app"],
    }
    shown = seen(repo, f"{DELEGATION}/proposal")
    records = [
        {"address": f"{DELEGATION}/option/wider", **wider},
        {"address": f"{DELEGATION}/proposal", "chose": "wider", "why": "more", "seen": shown},
    ]
    code, lines = w(repo, "put", json.dumps(records))
    assert code == cli.OK, lines
    text = "\n".join(w(repo, "review", "--all")[1])
    assert "   Drops from the answer in force: nothing" in text, text
    assert "   Adds to it: the agent may answer for you: product/app/area/app" in text, text
