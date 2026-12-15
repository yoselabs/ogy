"""Decision software/writes/rule/put-tries-changed-options: a put tries an option as if chosen when it adds the option or changes
an effect of it (`sets`, `delegates`), or writes the proposal (every option); an option it leaves as it was is not tried, and
its choice is refused when it is answered."""

import json
lazy from pathlib import Path

import pytest
from tests.test_writes import w
from tests.v1_fixtures import REASON, seen, shown

from ogy import cli

GOAL, OLD, FEE, ASK = "product/app/goal/lend", "product/app/goal/old", "product/app/capability/late-fee", "product/app/decision/lend-q"
SRC = ["code:app.py#lend"]
FOR_GOAL = {"label": "Lending", "decided": "The fee serves lending.", "sets": {FEE: {"says": "A late fee.", "realizes": [GOAL]}}}
FOR_OLD = {"label": "Old", "decided": "The fee serves the old goal.", "sets": {FEE: {"says": "A late fee.", "realizes": [OLD]}}}
SAID = ("--where", "ai:claude/1", "--at", "2026-11-12T10:05:00+01:00", "--decided", "The fee serves the old goal")


def _put(repo: Path, *records: dict[str, object]) -> tuple[int, list[str]]:
    return w(repo, "put", json.dumps(shown(repo, list(records))))


def _decision(**fields: object) -> dict[str, object]:
    return {"address": ASK, **fields}


@pytest.fixture
def old_failing(repo: Path) -> Path:
    """A decision whose `old` option was fine when written and would fail now: the goal it names was removed since."""
    first = _decision(
        because=[REASON],
        question="What is the fee for?",
        context="One word.",
        options={"goal": FOR_GOAL, "old": FOR_OLD},
        proposal={"chose": "goal", "why": "w"},
    )
    goals: list[dict[str, object]] = [{"address": goal, "says": f"Goal {goal}.", "because": [REASON]} for goal in (GOAL, OLD)]
    fee: dict[str, object] = {"address": FEE, "says": "A late fee.", "realizes": [GOAL], "src": SRC}
    code, lines = _put(repo, *goals, fee, first)
    assert code == cli.OK, lines
    assert w(repo, "remove", OLD, "--why", "no longer a goal")[0] == cli.OK
    return repo


def _refused(lines: list[str], option: str) -> bool:
    return any(line.startswith(f"refused: {ASK}/option/{option}, if chosen: ") for line in lines)


def test_a_context_edit_passes_beside_an_old_option_that_would_fail(old_failing: Path) -> None:
    code, lines = _put(old_failing, _decision(context="Another word."))
    assert code == cli.OK, lines


def test_a_wording_change_is_not_an_effect_and_an_effect_change_that_would_fail_is_refused(old_failing: Path) -> None:
    both = {"goal": FOR_GOAL, "old": {**FOR_OLD, "label": "Older", "decided": "The fee serves the older goal."}}
    code, lines = _put(old_failing, _decision(options=both))
    assert code == cli.OK, lines  # label and decided are wording: the old option is not tried
    worse = {"goal": FOR_GOAL, "old": {**FOR_OLD, "sets": {FEE: {"says": "A late fee, changed.", "realizes": [OLD]}}}}
    code, lines = _put(old_failing, _decision(options=worse))
    assert code == cli.REFUSED and _refused(lines, "old") and not _refused(lines, "goal"), lines


def test_a_new_option_that_would_fail_is_refused(old_failing: Path) -> None:
    sets = {FEE: {"says": "A late fee.", "realizes": ["product/app/goal/gone"]}}
    gone = {"label": "Gone", "decided": "The fee serves a goal.", "sets": sets}
    code, lines = _put(old_failing, _decision(options={"goal": FOR_GOAL, "old": FOR_OLD, "gone": gone}))
    assert code == cli.REFUSED and _refused(lines, "gone") and not _refused(lines, "old"), lines


def test_a_put_that_writes_the_proposal_tries_every_option(old_failing: Path) -> None:
    code, lines = _put(old_failing, _decision(proposal={"chose": "goal", "why": "a new reason"}))
    assert code == cli.REFUSED and _refused(lines, "old"), lines


def test_an_untouched_failing_option_is_refused_when_it_is_answered(old_failing: Path) -> None:
    code, lines = w(old_failing, "answer", ASK, "old", "--seen", seen(old_failing, ASK), "--said", "For the old goal", *SAID)
    assert code == cli.REFUSED, lines
    assert any("dangling-link" in line for line in lines), lines
