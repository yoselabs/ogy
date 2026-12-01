"""From `ogy init` and the person's one sentence to a valid starter card: the recipe AGENTS.md prints is put as printed, the
owner answers a reading, the goal gets its `because` and the card moves out of the inbox.

Built here: decision product/inspection/decision/starter-card.
Built here: decision product/inspection/decision/card-area.
Built here: decision product/inspection/decision/card-readings.
Built here: decision product/inspection/decision/relayed-reason-wait.
"""

import json
import os
import re
lazy from pathlib import Path

import pytest
from git_porcelain import run_git
from tests.conftest import ogy

from ogy import cli

CARD, PAIN, GOAL = "product/inbox/decision/checkout-broken", "product/inbox/pain/checkout-fails", "product/inbox/goal/checkout-works"
WHERE = ("--where", "ai:test/1")


def _fresh(tmp_path: Path) -> list[object]:
    """An empty repository after `ogy init`, and the starter card its AGENTS.md prints, parsed as it would be put."""
    run_git(tmp_path, "init", "-q", "-b", "main", ambient=os.environ)
    assert cli.run(["--repo", str(tmp_path), "init", "--land", "main"])[0] == cli.OK
    text = (tmp_path / "AGENTS.md").read_text()
    found = re.search(r"put '(\[\{\"address\": \"product/inbox/area/inbox\".*?\])'`", text, re.DOTALL)
    assert found is not None, "AGENTS.md prints no starter card"
    records = json.loads(found.group(1))
    assert isinstance(records, list)
    return records


def test_a_fresh_init_and_the_printed_starter_card_pass_check(tmp_path: Path) -> None:
    records = _fresh(tmp_path)
    code, lines = ogy(tmp_path, "--rev", ".", "put", json.dumps(records))
    assert code == cli.OK, lines
    assert lines[-1].startswith(f"do now (owner): answer {CARD} in ogy review"), lines  # the why waits on the owner
    assert ogy(tmp_path, "--rev", ".", "check") == (cli.OK, ["ok"])


@pytest.mark.parametrize(
    ("reading", "because", "kept"),
    [
        ("pain", [PAIN], ["pain/checkout-fails", "goal/checkout-works"]),
        ("relayed", ["unknown"], ["goal/checkout-works"]),
        ("task", None, []),
    ],
)
def test_each_reading_answered_moves_out_of_the_inbox_and_checks_clean(
    tmp_path: Path, reading: str, because: list[str] | None, kept: list[str]
) -> None:
    """In the printed order: answer, the goal's because, then move to the area."""
    assert ogy(tmp_path, "--rev", ".", "put", json.dumps(_fresh(tmp_path)))[0] == cli.OK
    said = ("--said", "Read it so", *WHERE, "--decided", f"The sentence checkout is broken is read as {reading}.")
    assert ogy(tmp_path, "--rev", ".", "answer", CARD, reading, *said)[0] == cli.OK
    if because:
        assert ogy(tmp_path, "--rev", ".", "put", json.dumps([{"address": GOAL, "because": because}]))[0] == cli.OK
    assert ogy(tmp_path, "--rev", ".", "put", json.dumps([{"address": "product/shop/area/shop", "says": "Buying."}]))[0] == cli.OK
    for address in [CARD, *(f"product/inbox/{rest}" for rest in kept)]:
        assert ogy(tmp_path, "--rev", ".", "move", address, "shop")[0] == cli.OK
    assert ogy(tmp_path, "--rev", ".", "check") == (cli.OK, ["ok"])
    shown = [ogy(tmp_path, "--rev", ".", "show", address) for address in (CARD, PAIN, GOAL)]
    # the inbox holds no entry; an address the answer said no to stays named, as not existing, by the moved card
    assert all(code == cli.NOT_FOUND or ": does not exist: decided no in " in lines[0] for code, lines in shown), shown
    side = ogy(tmp_path, "--rev", ".", "work")[1][-2]
    owed = "waiting on the owner, not stopping: 1 relayed reason(s) owed (because: [unknown])"
    assert (side == owed) is (reading == "relayed"), side  # the owed reason rides on the side line and stops nothing
    if reading == "relayed":  # the marker goes, and so does the side line
        cleared = {"address": "product/shop/goal/checkout-works", "because": None}
        assert ogy(tmp_path, "--rev", ".", "put", json.dumps([cleared]))[0] == cli.OK
        assert not ogy(tmp_path, "--rev", ".", "work")[1][-2].startswith("waiting on the owner")


def _card(sentence: str, goal: str, says: str) -> dict[str, object]:
    """A starter card whose words name no pain: wanted, relayed and task, the first two giving the one goal the same fields."""
    given = {goal: {"says": says}}
    options = {
        "wanted": {"label": "A result wanted, with no pain behind it", "sets": given},
        "relayed": {"label": "Given to me; the reason is not known", "sets": given},
        "task": {"label": "A plain task: nothing to keep", "sets": {goal: None}},
    }
    proposal = {"chose": "wanted", "why": "The words name a result and no pain.", "heard": sentence}
    address = f"product/inbox/decision/{goal.rsplit('/', 1)[1]}"
    return {"address": address, "question": f"What does {sentence} ask for?", "options": options, "proposal": proposal}


@pytest.mark.parametrize(
    ("sentence", "goal", "says"),
    [
        ("I want a babushka game", "product/inbox/goal/babushka-game", "People play a babushka game."),
        ("Rewrite it in Rust", "product/inbox/goal/runs-in-rust", "The product runs as Rust code."),
    ],
)
def test_a_sentence_with_no_pain_is_a_card_of_three_readings(tmp_path: Path, sentence: str, goal: str, says: str) -> None:
    area = _fresh(tmp_path)[0]
    records = [area, _card(sentence, goal, says), {"address": goal, "says": says}]
    code, lines = ogy(tmp_path, "--rev", ".", "put", json.dumps(records))
    assert code == cli.OK and lines[-1].startswith("do now (owner): answer product/inbox/decision/"), lines
    assert ogy(tmp_path, "--rev", ".", "check") == (cli.OK, ["ok"])


def test_an_owed_reason_is_no_evidence_without_the_card(tmp_path: Path) -> None:
    _fresh(tmp_path)
    goal = {"address": "product/shop/goal/lend", "says": "Members borrow tools.", "because": ["unknown"]}
    area = {"address": "product/shop/area/shop", "says": "Lending."}
    code, lines = ogy(tmp_path, "--rev", ".", "put", json.dumps([area, goal]))
    assert code == cli.REFUSED and "`because: [unknown]` is a relayed reason owed, not evidence" in " ".join(lines), lines


def test_one_answer_to_the_pain_reading_agrees_to_the_pain_and_its_goal(tmp_path: Path) -> None:
    """Decision product/inspection/decision/pain-with-goal: the pain gets no card of its own after the card's answer."""
    assert ogy(tmp_path, "--rev", ".", "put", json.dumps(_fresh(tmp_path)))[0] == cli.OK
    said = ("--said", "Read it so", *WHERE, "--decided", "The sentence checkout is broken is read as pain.")
    assert ogy(tmp_path, "--rev", ".", "answer", CARD, "pain", *said)[0] == cli.OK
    review = ogy(tmp_path, "--rev", ".", "review")[1]
    assert not [line for line in review if PAIN in line or GOAL in line], review


def _yes_or_no(address: str, question: str, entry: str, fields: dict[str, str], heard: str) -> dict[str, object]:
    options = {"yes": {"label": "Yes", "sets": {entry: fields}}, "no": {"label": "No", "sets": {entry: None}}}
    return {"address": address, "question": question, "options": options, "proposal": {"chose": "yes", "why": "w", "heard": heard}}


def test_a_detail_said_in_passing_stops_nothing(tmp_path: Path) -> None:
    """Decision product/inspection/decision/detail-sentence: a decision with `heard` that sets the detail rides on the side line."""
    _fresh(tmp_path)
    dog, says = "product/game/entity/dog", {"says": "The dog is a dachshund called Kolbaska."}
    detail = _yes_or_no("product/game/decision/dog", "Is the dog a dachshund called Kolbaska?", dog, says, "The dog is Kolbaska")
    area = {"address": "product/game/area/game", "says": "The babushka game."}
    code, lines = ogy(tmp_path, "--rev", ".", "put", json.dumps([area, detail, {"address": dog, **says}]))
    assert code == cli.OK and lines[-2] == "waiting on the owner, not stopping: 1 decision(s) (ogy review)", lines
    assert lines[-1].startswith("do now (agent): "), lines


def test_a_software_sentence_goes_to_the_software_inbox(tmp_path: Path) -> None:
    """Decision product/inspection/decision/card-area: each layer has its inbox."""
    _fresh(tmp_path)
    rust, says = "software/inbox/dependency/rust", {"says": "The Rust toolchain builds the code."}
    card = _yes_or_no("software/inbox/decision/rust", "What does rewrite it in Rust ask for?", rust, says, "Rewrite it in Rust")
    inbox = {"address": "software/inbox/area/inbox", "says": "Starter cards: sentences about the software alone."}
    assert ogy(tmp_path, "--rev", ".", "put", json.dumps([inbox, card, {"address": rust, **says}]))[0] == cli.OK
    assert ogy(tmp_path, "--rev", ".", "check") == (cli.OK, ["ok"])
