"""The write commands: put and answer; each checked, atomic and under the lock."""

import asyncio
import datetime as dt
import json
import os
lazy from pathlib import Path

import any_yaml
import pytest
from fastmcp.exceptions import ToolError
from git_porcelain import git_dir, run_git
from process_lock import ProcessLock
from tests.conftest import commit
from tests.v1_fixtures import REASON, dig, ogy, quiet, seen, write, wrote

from ogy import cli, ops
from ogy import put as putting
from ogy.mcp_server import build
from ogy.target import Target

OPTIONS = (
    "{one: {label: One, decided: One, sets: {product/app/quantity/fee: {is: 1}}},"
    " two: {label: Two, decided: Two, sets: {product/app/quantity/fee: {is: 2}}}}"
)


def w(repo: Path, *argv: str) -> tuple[int, list[str]]:
    return quiet(write(repo, "--rev", ".", *argv))


def put(repo: Path, address: str, **fields: object) -> tuple[int, list[str]]:
    return w(repo, "put", json.dumps({"address": address, **fields}))


def tree(repo: Path) -> dict[str, str]:
    return {p.relative_to(repo).as_posix(): p.read_text() for p in sorted((repo / "docs/kb").rglob("*.yml"))}


@pytest.fixture
def decided(repo: Path) -> Path:
    code, lines = put(
        repo,
        "product/app/decision/fee-amount",
        because=[REASON],
        question="How much is the fee?",
        options=any_yaml.load(OPTIONS),
        proposal={"chose": "two", "why": "a guess"},
    )
    assert code == cli.OK, lines
    return repo


WAIT = {"says": "The wait.", "is": 3, "unit": "days", "src": ["code:app.py#lend"]}


def test_put_adds_an_entry_that_checks_clean(repo: Path) -> None:
    code, lines = put(repo, "product/app/quantity/wait", **WAIT)
    assert (code, lines[0]) == (cli.OK, "added product/app/quantity/wait")
    assert lines[1:] == [
        "  next (knowledge base): unused product/app/quantity/wait: a quantity nothing links to",
        "  next (build): unbuilt product/app/quantity/wait",  # a quantity is tracked by place
    ]  # next-on-write
    assert "id: wait" in (repo / "docs/kb/product/app/quantities.yml").read_text()
    assert w(repo, "check")[0] == cli.OK


def test_put_takes_kind_area_and_id_for_an_address(repo: Path) -> None:
    record = json.dumps({"kind": "quantity", "layer": "product", "area": "app", "id": "wait", **WAIT})
    assert wrote(w(repo, "put", record)) == (cli.OK, ["added product/app/quantity/wait"])


def test_put_takes_an_array_in_one_call_and_changes_what_exists(repo: Path) -> None:
    records = [
        {"address": "product/app/quantity/wait", **WAIT},
        {"address": "product/app/quantity/fee", "is": 5},
        {"address": "product/app/quantity/fee", "title": "A fee"},
    ]
    done = wrote(w(repo, "put", json.dumps(records[:2])))
    assert done == (cli.OK, ["added product/app/quantity/wait", "changed product/app/quantity/fee"])
    text = (repo / "docs/kb/product/app/quantities.yml").read_text()
    assert "is: 5" in text and "The fee." in text  # the fields not named stay
    fee = "product/app/quantity/fee"
    assert put(repo, fee, title="A name")[0] == cli.OK and put(repo, fee, title=None)[0] == cli.OK
    assert "title" not in (repo / "docs/kb/product/app/quantities.yml").read_text() and w(repo, "check") == (cli.OK, ["ok"])


def test_put_reads_yaml_arguments_a_file_and_several_arguments(repo: Path, tmp_path: Path) -> None:
    yaml_text = "- {address: product/app/quantity/wait, says: The wait., is: 3, unit: days, src: [code:app.py#lend]}\n"
    assert wrote(w(repo, "put", yaml_text)) == (cli.OK, ["added product/app/quantity/wait"])
    file = tmp_path / "more.yml"
    file.write_text("- {address: product/app/quantity/late, says: Late., is: 1, unit: days, src: [code:app.py#lend]}\n")
    two = json.dumps({"address": "product/app/quantity/fee", "is": 9})
    done = wrote(w(repo, "put", two, "--file", str(file)))
    assert done == (cli.OK, ["changed product/app/quantity/fee", "added product/app/quantity/late"])


def test_put_checks_the_batch_together_and_writes_nothing_when_one_is_refused(repo: Path) -> None:
    before = tree(repo)
    good = {"address": "product/app/quantity/wait", **WAIT}
    refusals = [
        {"address": "product/app/quantity/fee", "says": "x", "is": 1, "unit": "EUR", "colour": "red"},  # an unknown field
        {"address": "product/app/quantity/other", "says": "x", "src": ["code:app.py#lend"]},  # required fields missing
        {"address": "product/app/quantity/Bad_Id", **WAIT},
        {"address": "product/app/nothing/x"},
        {
            "address": "product/app/decision/q",
            "because": [REASON],
            "question": "Q?",
            "answers": [{"chose": "a"}],
        },  # answers have their own command
        {"address": "product/app/quantity/fee", "agreed": {"hash": "000000000000"}},  # only reply agrees
        {"address": "product/app/quantity/fee", "is": "many"},
        {"address": "product/app/quantity/none-yet", "is": 1},  # a change to what does not exist is an add: it lacks its fields
        {"address": "product/app/workflow/borrow/step/ask/choice/go/nope/x"},
        {"kind": "quantity", "layer": "product", "area": "app"},
        {"address": "product/app/quantity/wait", "kind": "quantity", "layer": "product", "area": "app", "id": "wait"},
    ]
    for bad in refusals:
        code, lines = w(repo, "put", json.dumps([good, bad]))
        assert code == cli.REFUSED and lines[0].startswith("refused:") and "record 2" in lines[0], (bad, lines)
        assert tree(repo) == before
    assert w(repo, "put", json.dumps([good, good]))[0] == cli.REFUSED and tree(repo) == before  # the same address twice
    assert w(repo, "put")[0] == cli.REFUSED and w(repo, "put", "not: [valid")[0] == cli.REFUSED and tree(repo) == before


def test_a_batch_that_breaks_the_base_is_put_back(repo: Path) -> None:
    before = tree(repo)
    ok = {"address": "product/app/quantity/wait", **WAIT}
    code, lines = w(
        repo,
        "put",
        json.dumps(
            [
                ok,
                {
                    "address": "product/app/interface/page2",
                    "says": "Another page.",
                    "form": "web",
                    "src": ["code:app.py#lend"],
                    "serves": ["product/app/workflow/borrow/step/nowhere"],
                },
            ]
        ),
    )
    assert code == cli.REFUSED and "dangling-link" in lines[0]
    assert tree(repo) == before


def test_a_decision_and_the_entry_its_options_set_arrive_in_one_call(repo: Path) -> None:
    options = {
        "keep": {"label": "Keep", "decided": "Keep", "sets": {"product/app/capability/late-fee": {"says": "A late fee is charged."}}},
        "drop": {"label": "Drop", "decided": "Drop", "sets": {"product/app/capability/late-fee": None}},
    }
    records = [
        {
            "address": "product/app/decision/late-fee-q",
            "because": [REASON],
            "question": "Keep the late fee?",
            "options": options,
            "proposal": {"chose": "keep", "why": "built"},
        },
        {"address": "product/app/capability/late-fee", "says": "A late fee is charged.", "src": ["code:app.py#lend"]},
    ]
    assert wrote(w(repo, "put", json.dumps(records))) == (
        cli.OK,
        ["added product/app/decision/late-fee-q", "added product/app/capability/late-fee"],
    )
    assert w(repo, "check") == (cli.OK, ["ok"])


def test_an_option_that_removes_an_entry_changed_in_the_same_put_trials_as_a_recorded_removal(repo: Path) -> None:
    """Friction #58: an option that sets a committed entry to null is tried as the answer would remove it, its ledger item
    recording the entry as the base had it, so a put that changes that entry is not refused as removed-unrecorded."""
    fee = "product/app/capability/late-fee"

    def options(says: str) -> dict[str, object]:
        return {
            "keep": {"label": "Keep", "decided": "Keep", "sets": {fee: {"says": says}}},
            "drop": {"label": "Drop", "decided": "Drop", "sets": {fee: None}},
        }

    decision = {
        "address": "product/app/decision/late-fee-q",
        "because": [REASON],
        "question": "Keep the late fee?",
        "proposal": {"chose": "keep", "why": "w"},
    }
    fee_record = {"address": fee, "says": "A late fee is charged.", "src": ["code:app.py#lend"]}
    records = [{**decision, "options": options("A late fee is charged.")}, fee_record]
    old = {"address": "product/app/capability/old-fee", "says": "An old fee.", "src": ["code:app.py#lend"]}
    assert w(repo, "put", json.dumps([*records, old]))[0] == cli.OK
    commit(repo, "late fee")
    run_git(repo, "checkout", "-q", "-b", "work", ambient=os.environ)  # a branch ahead of main: checked against main
    assert w(repo, "remove", old["address"], "--why", "no longer charged")[0] == cli.OK
    commit(repo, "old fee gone")
    per_day = "A late fee is charged per day."
    changed = [{"address": decision["address"], "options": options(per_day)}, {"address": fee, "says": per_day}]
    before = tree(repo)
    code, lines = w(repo, "put", json.dumps(changed))
    assert code == cli.OK, lines
    assert tree(repo) != before and not any("removed.yml" in path for path in set(tree(repo)) - set(before))  # the trial left no ledger


def test_an_option_that_would_fail_if_chosen_is_refused_at_its_put(repo: Path) -> None:
    """Decision software/writes/decision/every-option-would-land (answered trial): each option is checked as if chosen, on a
    trial copy, so the owner's answer is never the write that fails; the trial leaves no file behind."""
    fee, goal, gone = "product/app/capability/late-fee", "product/app/goal/lend", "product/app/goal/gone"
    options = {
        "lend": {
            "label": "For lending",
            "decided": "The late fee serves lending.",
            "sets": {fee: {"says": "A late fee.", "realizes": [goal]}},
        },
        "gone": {
            "label": "For a goal",
            "decided": "The late fee serves a goal.",
            "sets": {fee: {"says": "A late fee.", "realizes": [gone]}},
        },
    }
    decision = {"address": "product/app/decision/fee-for", "because": [REASON], "question": "What is the fee for?", "options": options}
    records = [
        {**decision, "proposal": {"chose": "lend", "why": "w"}},
        {"address": goal, "says": "Members borrow tools.", "src": ["code:app.py#lend"]},
        {"address": fee, "says": "A late fee.", "realizes": [goal], "src": ["code:app.py#lend"]},
    ]
    before = tree(repo)
    code, lines = w(repo, "put", json.dumps(records))
    assert code == cli.REFUSED, lines
    assert any(line.startswith("refused: product/app/decision/fee-for/option/gone, if chosen: ") and gone in line for line in lines), lines
    assert tree(repo) == before
    options["gone"]["sets"] = {fee: {"says": "A fee for returning late.", "realizes": [goal]}}
    assert w(repo, "put", json.dumps(records))[0] == cli.OK


def test_put_adds_a_part_under_a_parent_of_the_same_call_and_to_one_that_exists(repo: Path) -> None:
    stay = {"address": "product/app/workflow/borrow/step/ask/choice/stay", "label": "Stay", "then": "product/app/workflow/borrow/end/done"}
    assert w(repo, "put", json.dumps(stay))[0] == cli.OK and "stay" in (repo / "docs/kb/product/app/workflow/borrow.yml").read_text()
    options = {"keep": {"label": "Keep", "decided": "Keep", "sets": {"product/app/quantity/fee": {"is": 2}}}}
    records = [
        {"address": "product/app/decision/q2/proposal", "chose": "keep", "why": "built"},
        # the part comes before its parent: still added after
        {"address": "product/app/decision/q2", "because": [REASON], "question": "Keep the fee?", "options": options},
    ]
    done = wrote(w(repo, "put", json.dumps(records)))
    assert done == (cli.OK, ["added product/app/decision/q2", "added product/app/decision/q2/proposal"])
    assert w(repo, "check") == (cli.OK, ["ok"])


def test_put_never_reuses_a_removed_id(repo: Path) -> None:
    assert w(repo, "remove", "software/app/handler/lend", "--why", "not needed")[0] == cli.OK
    code, _ = put(
        repo, "software/app/handler/lend", says="x", performs=["product/app/workflow/borrow/step/ask/choice/go"], src=["code:app.py#lend"]
    )
    assert code == cli.REFUSED


def test_new_set_agree_and_message_are_gone(repo: Path) -> None:
    for command in ("new", "set", "agree", "message"):
        with pytest.raises(SystemExit):
            w(repo, command, "x")


SAID = ("--where", "ai:claude/1", "--at", "2026-11-12T10:05:00+01:00", "--decided", "The fee is set as answered")


def test_answer_keeps_a_paraphrase_when_and_where_and_agrees_to_what_it_sets(decided: Path) -> None:
    code, lines = w(decided, "answer", "product/app/decision/fee-amount", "one", "--said", "One euro is enough", *SAID)
    assert code == cli.OK, lines
    assert lines == [
        "product/app/decision/fee-amount: answered one",
        "set product/app/quantity/fee",
        "  next (build): unbuilt product/app/quantity/fee",
    ]
    assert "is: 1" in (decided / "docs/kb/product/app/quantities.yml").read_text()
    answers = dig(any_yaml.load((decided / "docs/kb/product/app/decision/fee-amount.yml").read_text()), "answers")
    assert isinstance(answers, list)
    (answered,) = answers
    assert dict(answered) == {"chose": "one", "said": "One euro is enough", "at": "2026-11-12T10:05:00+01:00", "where": "ai:claude/1"}
    assert not list((decided / "docs/kb").rglob("message")) and w(decided, "check") == (cli.OK, ["ok"])
    shown = w(decided, "show", "product/app/quantity/fee")[1]
    assert any("decided by you" in line for line in shown)  # the answer agrees to what the option sets, as its card showed it
    assert "You said (paraphrased): One euro is enough" in w(decided, "show", "product/app/decision/fee-amount")[1]


def test_answer_defaults_to_now_with_an_offset(decided: Path) -> None:
    now = ops.writes.utc_now()
    ops.run_answer(Target(decided, rev="."), "product/app/decision/fee-amount", "one", "One", "ai:claude/1", now=lambda: now)
    assert now.isoformat() in (decided / "docs/kb/product/app/decision/fee-amount.yml").read_text()


def test_answer_note_is_shown_and_listed_by_dropped(decided: Path) -> None:
    kind = "product/app/decision/fee-amount"
    code, lines = w(decided, "answer", kind, "two", "--said", "Two for now", *SAID, "--note", "for now; challenge it later")
    assert code == cli.OK, lines
    assert any("note: for now; challenge it later" in line for line in w(decided, "show", "product/app/quantity/fee")[1])
    assert w(decided, "dropped")[1] == [f"answer with a note (the owner's hedge or condition): {kind}"]
    assert "dropped: 1 (ogy dropped)" in w(decided, "status")[1]
    assert w(decided, "check") == (cli.OK, ["ok"])


def test_answer_refusals_leave_everything_as_it_was(decided: Path) -> None:
    before = tree(decided)
    said = ("--said", "One euro", *SAID)
    for argv in (
        ["product/app/decision/fee-amount", "three", *said],
        ["product/app/decision/none", "one", *said],
        ["product/app/decision/fee-amount", "one", "--said", " ", *SAID],
        ["product/app/decision/fee-amount", "one", "--said", "x", "--where", "nonsense"],
        ["product/app/decision/fee-amount", "one", "--said", "x", "--where", "ai:x", "--at", "2026-11-13"],
        ["product/app/decision/fee-amount", "one", *said, "--delegated", "product/app/decision/fee-amount"],
    ):  # no person's answer
        code, lines = w(decided, "answer", *argv)
        assert code == cli.REFUSED and lines[0].startswith("refused:"), (argv, lines)
    assert tree(decided) == before


FEE_QUESTION = "product/app/decision/fee-amount"


def test_an_answer_names_what_it_was_shown_and_a_changed_decision_is_refused(decided: Path) -> None:
    """Rule software/ontology/rule/claim-names-what-was-shown (probe P4): `answer` takes the fingerprint `show` and the
    review card print, options included; an answer naming an old one is refused and writes nothing."""
    shown = seen(decided, FEE_QUESTION)
    review = "\n".join(w(decided, "review")[1])
    assert f"fingerprint {shown} (ogy answer --seen)" in review, review
    option = {"address": f"{FEE_QUESTION}/option/one", "label": "One euro", "decided": "One euro"}
    assert w(decided, "put", json.dumps(option))[0] == cli.OK  # only a label changed, as in probe P1
    before = tree(decided)
    code, lines = quiet(ogy(decided, "--rev", ".", "answer", FEE_QUESTION, "one", "--seen", shown, "--said", "One", *SAID))
    assert code == cli.REFUSED and f"{FEE_QUESTION} changed since you were shown it" in lines[0], lines
    assert f"show it again (ogy show {FEE_QUESTION})" in lines[0] and tree(decided) == before
    with pytest.raises(SystemExit):  # every answer names it: a usage error
        ogy(decided, "--rev", ".", "answer", FEE_QUESTION, "one", "--said", "One", *SAID)
    assert tree(decided) == before
    now = seen(decided, FEE_QUESTION)
    assert quiet(ogy(decided, "--rev", ".", "answer", FEE_QUESTION, "one", "--seen", now, "--said", "One", *SAID))[0] == cli.OK
    tools = {tool.name: tool for tool in asyncio.run(build().list_tools())}
    assert "seen" in tools["answer"].parameters["required"]  # the same contract over MCP


def test_put_of_an_existing_entry_names_what_it_was_shown(decided: Path) -> None:
    """An update names the fingerprint its writer was shown (`seen`, never stored); a new address names none. In one batch,
    each existing record is read against the base as it was before the batch."""
    fee = "product/app/quantity/fee"

    def raw(*records: dict[str, object]) -> tuple[int, list[str]]:
        return quiet(ogy(decided, "--rev", ".", "put", json.dumps(list(records))))

    before, shown = tree(decided), seen(decided, fee)
    code, lines = raw({"address": fee, "says": "The fee, per day."})
    assert code == cli.REFUSED and f"{fee} exists: name the fingerprint you were shown" in lines[0], lines
    code, lines = raw({"address": "product/app/quantity/wait", **WAIT, "seen": shown})
    assert code == cli.REFUSED and "product/app/quantity/wait is new: it has no fingerprint to name" in lines[0], lines
    assert tree(decided) == before
    assert raw({"address": fee, "says": "The fee, per day.", "seen": shown})[0] == cli.OK
    assert "seen" not in (decided / "docs/kb/product/app/quantities.yml").read_text()
    code, lines = raw({"address": fee, "says": "The fee, per hour.", "seen": shown}, {"address": "product/app/quantity/wait", **WAIT})
    assert code == cli.REFUSED and f"record 1: {fee} changed since you were shown it" in lines[0], lines
    now: dict[str, object] = {"address": fee, "says": "The fee, per hour.", "seen": seen(decided, fee)}
    assert raw(now, {"address": "product/app/quantity/wait", **WAIT})[0] == cli.OK
    step = "product/app/workflow/borrow/step/ask"  # its fingerprint covers its keyed parts, which a record may give inline
    old = seen(decided, step)
    assert w(decided, "put", json.dumps({"address": f"{step}/choice/go", "label": "Borrow it"}))[0] == cli.OK
    code, lines = raw({"address": step, "choices": {"go": {"label": "Borrow", "then": "done"}}, "seen": old})
    assert code == cli.REFUSED and f"{step} changed since you were shown it" in lines[0], lines
    old = seen(decided, fee)  # a change to a link alone (`because`) is a change a writer was shown
    code, lines = w(decided, "put", json.dumps({"address": fee, "because": ["unknown"]}))
    assert code == cli.OK, lines
    code, lines = raw({"address": fee, "says": "The fee, per week.", "seen": old})
    assert code == cli.REFUSED and f"{fee} changed since you were shown it" in lines[0], lines


SCOPE = {"delegates": ["product/app/decision/fee-amount"]}  # what the delegation covers (decision delegation-is-checked)


def test_an_agent_answers_only_under_a_persons_answer_and_it_is_listed(decided: Path) -> None:
    options = {
        "agent": {
            "label": "The agent decides fees",
            "decided": "The agent decides fees",
            "sets": {"product/app/quantity/fee": {"unit": "EUR"}},
            **SCOPE,
        }
    }
    assert (
        put(
            decided,
            "product/app/decision/fees-delegated",
            because=[REASON],
            question="Who decides fees?",
            options=options,
            proposal={"chose": "agent", "why": "asked"},
        )[0]
        == cli.OK
    )
    agent = ("--delegated", "product/app/decision/fees-delegated")
    code, lines = w(decided, "answer", "product/app/decision/fee-amount", "two", "--said", "Two is small", *SAID, *agent)
    assert code == cli.REFUSED and "--delegated" in lines[0]  # the delegation has no person's answer yet
    assert w(decided, "answer", "product/app/decision/fees-delegated", "agent", "--said", "Decide fees for me", *SAID)[0] == cli.OK
    code, lines = w(decided, "answer", "product/app/decision/fee-amount", "one", "--said", "One is small", *SAID, *agent)
    assert code == cli.OK, lines
    text = (decided / "docs/kb/product/app/decision/fee-amount.yml").read_text()
    assert "from:" not in text and "delegated: product/app/decision/fees-delegated" in text
    assert w(decided, "check") == (cli.OK, ["ok"])
    assert any("by AI, for you" in line for line in w(decided, "show", "product/app/quantity/fee")[1])
    assert w(decided, "dropped")[1] == ["answer an agent gave under a delegation (the owner may veto): product/app/decision/fee-amount"]


def test_an_answered_proposal_is_inert_and_a_delegated_answer_is_shown_in_force(decided: Path) -> None:
    options = {
        "agent": {
            "label": "The agent decides fees",
            "decided": "The agent decides fees",
            "sets": {"product/app/quantity/fee": {"unit": "EUR"}},
            **SCOPE,
        }
    }
    assert (
        put(
            decided,
            "product/app/decision/fees-delegated",
            because=[REASON],
            question="Who decides fees?",
            options=options,
            proposal={"chose": "agent", "why": "asked"},
        )[0]
        == cli.OK
    )
    assert w(decided, "answer", "product/app/decision/fees-delegated", "agent", "--said", "Decide fees for me", *SAID)[0] == cli.OK
    agent = ("--delegated", "product/app/decision/fees-delegated")
    assert w(decided, "answer", "product/app/decision/fee-amount", "one", "--said", "One is small", *SAID, *agent)[0] == cli.OK
    assert not any("differs" in line for line in w(decided, "dropped")[1])  # the proposal (two) is inert after an answer
    text = "\n".join(w(decided, "review")[1])
    assert "Q1. delegated  product/app/decision/fee-amount" in text and "(recommended)" not in text
    assert "A. One  (in force, an agent's answer under your delegation)" in text and "AI proposal because" not in text
    code, lines = w(decided, "reply", "yes all", "--said", "Fine", "--where", "ai:claude/1", "--at", "2026-11-12T11:00:00+01:00")
    assert code == cli.OK and "product/app/decision/fee-amount answered: one" in lines[0], lines
    assert "delegated" not in "\n".join(w(decided, "review")[1])  # the owner's answer now: no card


def test_answer_that_says_no_removes_the_entry(repo: Path) -> None:
    options = {
        "keep": {"label": "Keep", "decided": "Keep", "sets": {"product/app/capability/late-fee": {"says": "A late fee is charged."}}},
        "drop": {"label": "Drop", "decided": "Drop", "sets": {"product/app/capability/late-fee": None}},
    }
    records = [
        {"address": "product/app/capability/late-fee", "says": "A late fee is charged.", "src": ["code:app.py#lend"]},
        {
            "address": "product/app/decision/late-fee-q",
            "because": [REASON],
            "question": "Keep the late fee?",
            "options": options,
            "proposal": {"chose": "keep", "why": "built"},
        },
    ]
    assert w(repo, "put", json.dumps(records))[0] == cli.OK
    commit(repo, "late fee")  # a removal is recorded against what was committed
    code, lines = w(repo, "answer", "product/app/decision/late-fee-q", "drop", "--said", "No late fee", *SAID)
    assert code == cli.OK and "removed product/app/capability/late-fee" in lines, lines
    assert not (repo / "docs/kb/product/app/capabilities.yml").exists()  # its last item removed: no empty list file (ogy-pdxy)
    assert w(repo, "find", "late", "--removed")[1][0].startswith("product/app/capability/late-fee")


def test_a_second_writer_is_refused_while_the_lock_is_held(repo: Path) -> None:
    git = git_dir(repo)
    assert git is not None
    before = tree(repo)
    with ProcessLock.acquire_exclusive(git / "ogy.lock"):
        code, lines = w(repo, "put", json.dumps({"address": "product/app/quantity/fee", "is": 9}))
    assert code == cli.REFUSED and "another ogy write" in lines[0] and tree(repo) == before


def test_writes_work_through_the_mcp_tools(repo: Path) -> None:
    names = {tool.name for tool in asyncio.run(build().list_tools())}
    assert {"put", "answer", "reply"} <= names and not {"new", "set", "agree", "init", "message"} & names
    record = json.dumps([{"address": "product/app/quantity/wait", **WAIT, "says": "- a wait."}])
    result = asyncio.run(build().call_tool("put", {"repo": str(repo), "records": [record]}))
    assert (result.structured_content or {}).get("exit_code") == cli.OK
    assert "- a wait." in (repo / "docs/kb/product/app/quantities.yml").read_text()
    with pytest.raises(ToolError, match="standard input"):
        asyncio.run(build().call_tool("put", {"repo": str(repo), "file": "-"}))


def test_a_put_into_a_new_area_brings_its_area_entry_whose_id_is_the_folder(repo: Path) -> None:
    rule = {"address": "product/loans/rule/late", "says": "A late tool costs a fee.", "src": ["code:app.py#lend"]}
    rule["constrains"] = ["product/app/quantity/fee"]
    code, lines = w(repo, "put", json.dumps(rule))
    assert code == cli.REFUSED and "missing-entry" in lines[0] and "product/loans/area/loans" in lines[0]
    wrong = {"address": "product/loans/area/fees", "says": "Fees."}
    code, lines = w(repo, "put", json.dumps([wrong, rule]))
    assert code == cli.REFUSED and "the name of its area" in lines[0]
    code, lines = w(repo, "put", json.dumps([{"address": "product/loans/area/loans", "says": "Loans and their fees."}, rule]))
    assert code == cli.OK and (repo / "docs/kb/product/loans/area.yml").read_text() == "says: Loans and their fees.\n"
    assert w(repo, "check") == (cli.OK, ["ok"]) and "product/loans/area" not in "\n".join(w(repo, "review")[1])


def test_an_answer_removes_a_state_after_the_transition_that_links_to_it(repo: Path) -> None:
    entity = "product/app/entity/loan"
    states = {"open": {"says": "Lent."}, "closed": {"says": "Back."}}
    sets = {f"{entity}/state/closed": {"says": "Back."}, f"{entity}/transition/close": {"to": "closed"}}
    options = {
        "keep": {"label": "Keep", "decided": "Keep", "sets": sets},
        "drop": {"label": "Drop", "decided": "Drop", "sets": {f"{entity}/state/closed": None, f"{entity}/transition/close": None}},
    }
    records = [
        {
            "address": entity,
            "says": "A loan.",
            "src": ["code:app.py#lend"],
            "states": states,
            "transitions": {"close": {"from": ["open"], "to": "closed"}},
        },
        {
            "address": "product/app/decision/loan-close",
            "because": [REASON],
            "question": "Do loans close?",
            "options": options,
            "proposal": {"chose": "keep", "why": "built"},
        },
    ]
    code, lines = w(repo, "put", json.dumps(records))
    assert code == cli.OK, lines
    code, lines = w(repo, "answer", "product/app/decision/loan-close", "drop", "--said", "Loans never close", *SAID)
    assert code == cli.OK and f"removed {entity}/state/closed" in lines and f"removed {entity}/transition/close" in lines, lines


def test_a_put_that_drops_parts_needs_a_why_and_records_each(repo: Path) -> None:
    step = "product/app/workflow/borrow/step/ask"
    assert w(repo, "put", json.dumps({"address": f"{step}/choice/skip", "label": "Skip", "then": "done"}))[0] == cli.OK
    commit(repo, "skip")  # a drop is recorded against what was committed
    record = json.dumps({"address": step, "choices": {"go": {"label": "Borrow", "then": "done"}}})
    code, lines = w(repo, "put", record)
    assert code == cli.REFUSED and f"drops {step}/choice/skip" in lines[0] and "--why" in lines[0], lines
    code, lines = w(repo, "put", record, "--why", "Nobody skips")
    assert code == cli.OK, lines
    removed_yml = (repo / "docs/kb/product/app/removed.yml").read_text()
    assert f"{step}/choice/skip" in removed_yml and "Nobody skips" in removed_yml


def test_a_dry_run_put_checks_the_whole_batch_and_writes_nothing(repo: Path) -> None:
    """product/capture/decision/put-dry-run, answered dry-run: `ogy put --dry-run` runs every check the write would (the
    records, the whole base after it, the parts it drops) and leaves every file as it was, refused or not."""
    step = "product/app/workflow/borrow/step/ask"
    assert w(repo, "put", json.dumps({"address": f"{step}/choice/skip", "label": "Skip", "then": "done"}))[0] == cli.OK
    commit(repo, "skip")
    before = tree(repo)
    good = {"address": "product/app/quantity/wait", **WAIT}
    assert w(repo, "put", "--dry-run", json.dumps(good)) == (
        cli.OK,
        ["would add product/app/quantity/wait", "dry run: every check passed; nothing was written"],
    )
    assert tree(repo) == before
    dangling = {"address": "product/app/interface/page2", "says": "Another page.", "form": "web", "src": ["code:app.py#lend"]}
    dangling["serves"] = ["product/app/workflow/borrow/step/nowhere"]
    code, lines = w(repo, "put", "--dry-run", json.dumps([good, dangling]))  # refused only after the write: the base is broken
    assert code == cli.REFUSED and "dangling-link" in lines[0] and tree(repo) == before
    drop = json.dumps({"address": step, "choices": {"go": {"label": "Borrow", "then": "done"}}})
    code, lines = w(repo, "put", "--dry-run", drop)
    assert code == cli.REFUSED and "--why" in lines[0] and tree(repo) == before
    code, lines = w(repo, "put", "--dry-run", drop, "--why", "Nobody skips")  # the removed.yml item is written, then put back
    assert (code, lines[0]) == (cli.OK, f"would change {step}") and tree(repo) == before
    assert (
        w(repo, "put", drop, "--why", "Nobody skips")[0] == cli.OK
        and "Nobody skips" in (repo / "docs/kb/product/app/removed.yml").read_text()
    )


def test_a_dropped_part_is_recorded_at_the_injected_clock(repo: Path) -> None:
    step = "product/app/workflow/borrow/step/ask"
    assert w(repo, "put", json.dumps({"address": f"{step}/choice/skip", "label": "Skip", "then": "done"}))[0] == cli.OK
    commit(repo, "skip")
    fixed = dt.datetime(2031, 2, 3, 4, 5, 6, tzinfo=dt.UTC)
    record: dict[object, object] = {"address": step, "choices": {"go": {"label": "Borrow", "then": "done"}}, "seen": seen(repo, step)}
    putting.put(Target(repo, rev="."), [record], "Nobody skips", now=lambda: fixed)
    assert "2031-02-03 04:05:06" in (repo / "docs/kb/product/app/removed.yml").read_text()


def test_because_to_a_decision_is_evidence_only_when_answered_or_it_sets_the_entry(decided: Path) -> None:
    """product/inspection/decision/because-as-evidence, answered answered-or-sets (ogy-t1jb): an unanswered decision that sets
    nothing of the entry grounds nothing, and the refusal names one remedy; a `because` to the decision that sets the entry is
    refused at once (software/ontology/decision/reason-one-home), so its answer is never refused later."""
    late = {"says": "A late fee is charged.", "because": ["product/app/decision/fee-amount"]}
    before = tree(decided)
    code, lines = put(decided, "product/app/capability/late-fee", **late)
    assert code == cli.REFUSED and tree(decided) == before
    remedy = (
        "refused: no-evidence: product/app/capabilities.yml product/app/capability/late-fee: capability needs evidence of its own: "
        "product/app/decision/fee-amount is unanswered and does not set this entry: "
        "move this entry from `because` to an option's `sets` of the decision that heard it"
    )
    assert [line for line in lines if "no-evidence" in line] == [remedy], lines
    sets = {"keep": {"label": "Keep", "decided": "Keep", "sets": {"product/app/capability/late-fee": {"says": late["says"]}}}}
    proposal: dict[str, object] = {"chose": "keep", "why": "heard"}
    proposed = {
        "address": "product/app/decision/late-fee-q",
        "because": [REASON],
        "question": "Keep the late fee?",
        "options": sets,
        "proposal": proposal,
    }
    record = {"address": "product/app/capability/late-fee", **late, "because": ["product/app/decision/late-fee-q"]}
    code, lines = w(decided, "put", json.dumps([proposed, record]))  # reason-one-home: the option that sets it is its reason
    twice = "drop product/app/decision/late-fee-q from because: the option that sets this entry is its reason"
    assert code == cli.REFUSED and next(line for line in lines if "reason-twice" in line).endswith(twice), lines
    assert tree(decided) == before
    record.pop("because")
    assert wrote(w(decided, "put", json.dumps([proposed, record])))[0] == cli.OK  # the decision that sets it is its evidence
    assert w(decided, "answer", "product/app/decision/late-fee-q", "keep", "--said", "Keep it", *SAID)[0] == cli.OK  # no trap
    assert w(decided, "answer", "product/app/decision/fee-amount", "one", "--said", "One euro", *SAID)[0] == cli.OK
    shown = {"says": "The fee is shown.", "because": late["because"]}
    assert wrote(put(decided, "product/app/capability/fee-shown", **shown))[0] == cli.OK  # an answered decision
    assert w(decided, "check") == (cli.OK, ["ok"])


def test_a_write_that_causes_a_finding_in_another_area_is_refused(repo: Path) -> None:
    """A term in the shared area that avoids a word the app's entries use makes a finding there, not in what the write touched:
    still refused (decision software/writes/decision/write-refuses-any-new-finding, answered anywhere)."""
    before = tree(repo)
    code, lines = put(repo, "product/shared/term/item", word="item", says="A thing a member borrows.", avoid=["tool"])
    assert code == cli.REFUSED, lines
    assert any("product/app/" in line and "tool" in line for line in lines), lines
    assert tree(repo) == before


def test_a_put_that_adds_a_decision_prints_the_closest_questions_asked_live_and_removed(decided: Path) -> None:
    """Decision software/writes/decision/question-asked-before (answered print-matches): never a refusal."""
    gone = {"address": "product/app/decision/late-fee", "because": [REASON], "question": "Is a late fee charged per day?"}
    assert put(decided, **gone)[0] == cli.OK
    commit(decided, "asked")  # a removal is recorded only for what the base had
    assert w(decided, "remove", gone["address"], "--why", "asked elsewhere")[0] == cli.OK
    code, lines = put(decided, "product/app/decision/fee-size", because=[REASON], question="How much should the late fee be per day?")
    assert code == cli.OK, lines
    near = [line.split(" is near ")[1].split(" (")[0] for line in lines if line.startswith("  asked before? ")]
    assert near == ["product/app/decision/late-fee", "product/app/decision/fee-amount"], lines
    assert "(removed)" in next(line for line in lines if "late-fee" in line)
    code, lines = put(decided, "product/app/decision/colour", because=[REASON], question="Which colour is the button?")
    assert code == cli.OK, lines
    assert not [line for line in lines if "asked before?" in line], lines


RULE = "product/app/rule/one-loan"
ASK = "product/app/workflow/borrow/step/ask"
BARE = {"address": RULE, "says": "One loan.", "src": ["code:app.py#lend"]}


@pytest.mark.parametrize(
    ("records", "code"),
    [
        ([BARE], cli.REFUSED),
        ([{**BARE, "constrains": ["product/app/quantity/fee"]}], cli.OK),
        ([BARE, {"address": ASK, "satisfies": [RULE]}], cli.OK),
        ([{**BARE, "proof": ["app.py::lend"]}], cli.OK),
    ],
)
def test_a_put_refuses_a_rule_that_links_to_nothing_and_has_no_proof(repo: Path, records: list[object], code: int) -> None:
    """Decision software/ontology/decision/decision-stands-alone, answered rule-needs-link: linked, satisfied in the same write,
    or proved; anything else is refused and nothing is written."""
    before = tree(repo)
    found, lines = w(repo, "put", json.dumps(records))
    assert found == code, lines
    if code == cli.REFUSED:
        assert tree(repo) == before and "a rule nothing satisfies, that constrains nothing and has no proof" in lines[0], lines


def test_a_put_that_cuts_a_rules_last_link_is_refused_and_a_backlog_rule_stays_work(repo: Path) -> None:
    assert w(repo, "put", json.dumps([BARE, {"address": ASK, "satisfies": [RULE]}]))[0] == cli.OK
    code, lines = w(repo, "put", json.dumps([{"address": ASK, "satisfies": None}]))
    assert code == cli.REFUSED and lines[0].startswith(f"refused: {RULE}: a rule nothing satisfies"), lines
    (repo / "docs/kb/product/app/rule/old.yml").write_text("says: Written before.\nsrc: ['code:app.py#lend']\n")  # the backlog
    code, lines = w(repo, "put", json.dumps([{"address": "product/app/rule/old", "says": "Written before put refused it."}]))
    assert code == cli.OK and any(line.startswith("  next (knowledge base): unused product/app/rule/old") for line in lines), lines
