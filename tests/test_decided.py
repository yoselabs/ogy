"""An answered decision reads as one line: the `decided` of the option its answer chose, printed by work items, show and
the board; unwritten, it is work; a field with `words` holds one line under that many words (decision
product/inspection/decision/decision-statement, answered stated)."""

from collections.abc import Callable, Mapping

from tests.conftest import Kb

from ogy.brief import sentence
from ogy.fieldwords import check_words
from ogy.model import Address, Problem
from ogy.receipts import Status, _unstated
from ogy.settle import decided_line

type Make = Callable[[Mapping[str, str | None] | None], Kb]

ASKED = "product/app/decision/how"
ANSWER = "answers: [{chose: quick, said: Quickly, at: '2026-11-12T10:05:00+01:00', where: 'ai:x'}]\n"


def at(made: Kb) -> Address:
    found = made.snapshot.resolve(ASKED)
    assert found is not None
    return found


def decision(decided: str | None, *, answered: bool = True) -> str:
    line = f", decided: {decided}" if decided else ""
    options = f"options:\n  quick: {{label: Quickly{line}}}\n  slow: {{label: Slowly}}\n"
    body = f"question: How?\n{options}proposal: {{chose: quick, why: Fast.}}\n"
    return body + (ANSWER if answered else "")


def test_an_answered_decision_reads_as_its_decided_line(kb: Make) -> None:
    made = kb({"product/app/decision/how.yml": decision("It is done quickly.")})
    assert decided_line(made.snapshot, at(made)) == "It is done quickly."
    assert sentence(made.snapshot, at(made)) == "It is done quickly."
    assert ASKED not in {item.address for item in _unstated(made.snapshot)}


def test_a_proposal_alone_keeps_the_question(kb: Make) -> None:
    made = kb({"product/app/decision/how.yml": decision("It is done quickly.", answered=False)})
    assert decided_line(made.snapshot, at(made)) is None
    assert sentence(made.snapshot, at(made)) == "How?"


def test_an_unwritten_line_is_work(kb: Make) -> None:
    made = kb({"product/app/decision/how.yml": decision(None)})
    assert [item.status for item in _unstated(made.snapshot) if item.address == ASKED] == [Status.UNSTATED]


def test_a_decided_line_is_short(kb: Make) -> None:
    made = kb({"product/app/decision/how.yml": decision(" ".join(["word"] * 25))})
    assert [f.problem for f in check_words(made.snapshot)] == [Problem.TOO_LONG]
