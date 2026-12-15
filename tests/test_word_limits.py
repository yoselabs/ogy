"""Word limits and the stamped `decided` line: a glossary term, a backticked span or a symbol counts 1 and emoji are refused
(decision software/writes/decision/glossary-word-count, answered term-is-one); `said` and the question are held to their limit
when written (software/writes/decision/word-limits-on-write); the chosen option's line answers to a hash ogy stamps
(software/checks/decision/outdated-decided) and an answer brings it (software/writes/decision/answer-needs-decided)."""

import json
import shutil
from pathlib import Path
lazy from collections.abc import Mapping

from tests.v1_fixtures import ogy, write

from ogy import cli
from ogy.fieldwords import Limited, count, problems
from ogy.model import Address, Problem

LIBRARY = Path(__file__).parent / "fixtures/tool-library"
REASON = "constitution/principle/members-first"  # a principle the tool library keeps
ROUNDING = "product/lending/decision/fee-rounding"
WHERE = ("--where", "ai:test/1", "--at", "2099-11-23T12:00:00+00:00")


def library(repo: Path) -> Path:
    shutil.copytree(LIBRARY, repo, dirs_exist_ok=True)
    return repo


def put(repo: Path, *records: Mapping[str, object]) -> tuple[int, list[str]]:
    return write(repo, "--rev", ".", "put", json.dumps(list(records)))


def test_a_term_a_backticked_span_and_a_symbol_each_count_one() -> None:
    assert count("The late fees are `product/lending/rule/x` → due.", [("late", "fee")]) == 6
    assert count("A late fee , is due", []) == 5  # bare punctuation is no word


def test_an_emoji_is_refused_and_the_detail_names_the_longest_clause() -> None:
    address = Address("product", "lending", (("decision", "x"),))
    assert [f.problem for f in problems(Limited(address, "x.yml", "said", "Done ✅", 25), [])] == [Problem.TOO_LONG]
    long = Limited(address, "x.yml", "said", "Short; " + " ".join(["word"] * 30), 25)
    (finding,) = problems(long, [])
    assert "not 31" in finding.detail and 'longest clause: "word word' in finding.detail


def test_a_changed_question_needs_its_decided_line_rewritten_in_the_same_write(repo: Path) -> None:
    library(repo)
    question = {"address": ROUNDING, "because": [REASON], "question": "Is a late fee counted per started day?"}
    code, lines = put(repo, question)
    assert code == cli.REFUSED and "outdated-decided" in lines[0]
    line = {"address": f"{ROUNDING}/option/up", "decided": "A late fee counts every started day."}
    assert put(repo, question, line)[0] == cli.OK
    assert ogy(repo, "--rev", ".", "check")[0] == cli.OK


def test_the_stamp_is_never_given_by_hand(repo: Path) -> None:
    library(repo)
    code, lines = put(repo, {"address": f"{ROUNDING}/option/up", "decided_of": "000000000000"})
    assert code == cli.REFUSED and "stamped by ogy" in " ".join(lines)


def test_an_answer_brings_the_line_and_keeps_its_paraphrase_short(repo: Path) -> None:
    library(repo)
    code, lines = write(repo, "--rev", ".", "answer", ROUNDING, "down", "--said", "Whole days", *WHERE)
    assert code == cli.REFUSED and "has no `decided`: pass --decided" in lines[0]
    wordy = " ".join(["word"] * 30)
    code, lines = write(repo, "--rev", ".", "answer", ROUNDING, "down", "--said", wordy, "--decided", "Fees count whole days.", *WHERE)
    assert code == cli.REFUSED and "too-long" in " ".join(lines)
    said = ("--said", "Whole days", "--decided", "Fees count whole days only.")
    assert write(repo, "--rev", ".", "answer", ROUNDING, "down", *said, *WHERE)[0] == cli.OK


def test_the_same_line_given_again_confirms_it_for_the_changed_question(repo: Path) -> None:
    """A put that changes the question and gives the unchanged `decided` line again restamps it: the agent read it anew."""
    library(repo)
    question = {"address": ROUNDING, "because": [REASON], "question": "Is a late fee rounded up to whole days, per tool?"}
    same = {"address": f"{ROUNDING}/option/up", "decided": "A late fee is rounded up to whole days."}
    assert put(repo, question, same)[0] == cli.OK
    assert ogy(repo, "--rev", ".", "check")[0] == cli.OK
