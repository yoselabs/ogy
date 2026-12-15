"""Decisions product/capture/decision/prevention-built-first (option `ranked`) and software/writes/decision/rule-decision-runs-its-check
(option `built-before-asked`): a decision with no answer is held out of review rounds only when its own proposal sets a rule that
constrains a decision, a review round or an entry and that rule's built line does not match it now; every other decision is asked.
A starter card and a decision asked again are never held; the card prints the rule's proofs and built line; the do-now line names the
build of an unbuilt rule an answered decision set to hold decisions ahead of all other work except a finding."""

import datetime as dt
import json
lazy from pathlib import Path

import any_yaml
import pytest
from tests.test_writes import OPTIONS, put, w
from tests.v1_fixtures import REASON, line_for, ogy

from ogy import built, cli
from ogy.target import Target

HOLD = "product/review/rule/hold-first"
CHECK = "product/review/rule/check-first"
PREVENTION = "product/review/decision/prevention"
GUARD = "product/app/decision/guard"
FEE = "product/app/decision/fee-amount"
STARTER = "product/inbox/decision/fee-heard"
SAID = ("--said", "Yes", "--where", "ai:claude/1")


def _constrains(says: str) -> dict[str, object]:
    return {"says": says, "constrains": ["product/review/entity/decision"]}


def _asking(chose: str, rule: str, fields: dict[str, object]) -> dict[str, object]:
    """A decision whose one option sets `rule` and whose proposal takes it."""
    option = {"label": "Yes", "decided": "A rule is set.", "sets": {rule: fields}}
    return {"because": [REASON], "question": "Set the rule?", "options": {chose: option}, "proposal": {"chose": chose, "why": "w"}}


@pytest.fixture
def prevented(repo: Path) -> Path:
    """An answered decision set the unbuilt rule `HOLD` (it constrains the product's decision entity); `FEE` proposes no rule."""
    prevention = {"address": PREVENTION, **_asking("hold", HOLD, _constrains("A new decision waits for the build."))}
    records = [
        {"address": "product/review/area/review", "says": "What the owner is asked."},
        {"address": "product/review/entity/decision", "says": "A question to the owner.", "src": ["code:app.py#lend"]},
        prevention,
        {"address": HOLD, **_constrains("A new decision waits for the build.")},
    ]
    code, lines = w(repo, "put", json.dumps(records))
    assert code == cli.OK, lines
    assert w(repo, "answer", PREVENTION, "hold", *SAID)[0] == cli.OK
    code, lines = put(
        repo, FEE, because=[REASON], question="How much?", options=any_yaml.load(OPTIONS), proposal={"chose": "two", "why": "g"}
    )
    assert code == cli.OK, lines
    return repo


def _guard(repo: Path, address: str = GUARD, rule: str = CHECK) -> None:
    """A decision with no answer whose proposal sets `rule`, written with it (a proposal in force sets entries that exist)."""
    fields = _constrains(f"The check {rule} runs before the decision is asked.")
    records = [{"address": address, **_asking("check", rule, fields)}, {"address": rule, **fields}]
    code, lines = w(repo, "put", json.dumps(records))
    assert code == cli.OK, lines


def _review(repo: Path) -> str:
    return "\n".join(w(repo, "review", "--all")[1])


def test_only_a_decision_whose_proposal_sets_an_unbuilt_check_rule_is_held_and_it_is_named(prevented: Path) -> None:
    """prevention-built-first, rule-decision-runs-its-check: the footer names each held decision with its rule; a decision
    proposing no such rule (or a starter card in the inbox, whatever it proposes) is listed."""
    _guard(prevented)
    starter = {"address": "product/inbox/area/inbox", "says": "Starter cards."}
    rule = "product/inbox/rule/starter-check"
    fields = _constrains("The starter check runs first.")
    card = {"address": STARTER, **_asking("check", rule, fields)}
    code, lines = w(prevented, "put", json.dumps([starter, card, {"address": rule, **fields}]))
    assert code == cli.OK, lines
    text = _review(prevented)
    assert FEE in text and STARTER in text, text
    assert f"{GUARD}: " not in text.split("held out of review")[0]
    assert f"held out of review: 1 decision(s) until their check rule is built (ogy work): {GUARD} ({CHECK})" in text, text


def test_a_decision_asked_again_is_never_held(prevented: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """rule-decision-runs-its-check: a decision with an answer is no new decision, whatever its new proposal sets."""
    _guard(prevented)
    said = (*SAID, "--at", "2026-11-12T10:05:00+01:00", "--decided", "The check is set as answered")
    assert w(prevented, "answer", GUARD, "check", *said)[0] == cli.OK
    monkeypatch.setattr("ogy.put.utc_now", lambda: dt.datetime.fromisoformat("2026-11-13T09:00:00+01:00"))
    code, lines = put(prevented, f"{GUARD}/proposal", chose="check", why="another reason")
    assert code == cli.OK, lines
    text = _review(prevented)
    assert f"again  {GUARD}" in text and "held out of review" not in text, text


def test_the_card_prints_the_rules_proofs_and_built_line_once_it_matches(prevented: Path) -> None:
    """rule-decision-runs-its-check: when the check rule is built the decision is asked, its card says so; a rule that holds
    nothing prints no such line."""
    _guard(prevented)
    assert f"{GUARD} ({CHECK})" in _review(prevented)  # held while the rule is unbuilt
    snapshot = Target(prevented).read()[1]
    rule = next(at for at in snapshot.entries if str(at) == CHECK)
    built.stamp(prevented / "docs/kb", "product/review/rule/check-first.yml", CHECK, line_for(snapshot, rule, prevented))
    text = _review(prevented)
    assert GUARD in text and "held out of review" not in text, text
    assert f"check rule {CHECK}: proofs: none named; built line: matches it now" in text, text


def test_the_do_now_line_names_the_holding_rules_build_ahead_of_other_work(prevented: Path) -> None:
    """prevention-built-first: ahead of all other work except a finding."""
    code, lines = ogy(prevented, "--rev", ".", "work")
    line = lines[-1]
    assert line.startswith(f"do now (agent): build {HOLD}: "), lines
    (prevented / "docs/kb/product/app/rule").mkdir(parents=True)
    (prevented / "docs/kb/product/app/rule/broken.yml").write_text("says: [\n")
    assert ogy(prevented, "--rev", ".", "work")[1][-1].startswith("do now (agent): fix bad-yaml on "), "a finding comes first"
    assert code in (cli.OK, cli.FINDINGS)
