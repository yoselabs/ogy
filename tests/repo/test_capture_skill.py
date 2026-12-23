"""The capture skill states the working rules no program can hold: a hand-off's sources, the second model's read and the
frozen set (decisions hand-off-carries-sources, second-model-reads and set-frozen-while-fixed, each answered as skill text).
A guard against the text being dropped or weakened; whether agents follow it is an eval (evals/ledger.md: untested)."""

import re
from pathlib import Path

SKILL = Path(__file__).parents[1].parent / "skills/ogy-capture/SKILL.md"


def section() -> str:
    text = SKILL.read_text()
    found = re.search(r"^## 9\. Hand-offs.*?(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    assert found is not None, "the capture skill has no hand-off section"
    return " ".join(found.group(0).split())


def test_a_hand_off_gives_each_facts_source_and_each_finding_in_the_reviewers_words() -> None:
    """product/capture/rule/hand-off-carries-sources."""
    text = section()
    assert "give each fact with the address or the command output it rests on" in text
    assert "as the reviewer's exact text, or as a condition the receiver can check, never in your own words" in text


def test_re_asks_delegations_and_rule_setters_are_read_by_another_model_before_review() -> None:
    """product/review/rule/second-model-reads."""
    text = section()
    assert "asks an answered decision again, names `delegates` or sets a rule is read once, on its change" in text
    assert "by a model other than the one that wrote it, before it enters a review round, whichever agent wrote it" in text
    assert "The reader also lists every file outside the knowledge base that the decision" in text
    assert "makes false. Fix each finding" in text
    assert "Fix each finding, or write it as an option of that decision" in text


def test_a_reviewed_set_takes_no_new_decision_and_each_fix_is_re_read_against_its_finding() -> None:
    """product/review/rule/set-frozen-while-fixed."""
    text = section()
    assert "until the reviewer clears them, a new decision is still written" in text
    assert "held out of that set's review round" in text
    assert "each fix is re-read against its own finding, not the whole set again" in text
