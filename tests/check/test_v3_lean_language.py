"""The lean language: `put` refuses a changed long, plain-less or two-text question or label, `check` lists the existing ones as hints."""

import pytest
from tests.write.test_v3_put_refusals import create, patch

from ogy.check.checks import check
from ogy.check.lean_language import problems
from ogy.entries.model import Record, Value
from ogy.entries.rules import Rule
from ogy.storage.snapshot import Snapshot

LONG = " ".join(["word"] * 26) + "."


def shop(says="Should it ship?", labels=("Yes.", "No.")):
    snapshot = Snapshot()
    snapshot.add(Record({"kind": "pain", "id": "slip", "area": "shop"}))
    options: list[Value] = [{"id": f"o{index}", "label": label} for index, label in enumerate(labels)]
    snapshot.add(Record({"kind": "decision", "id": "ask", "area": "shop", "because": ["pain/slip"], "says": says, "options": options}))
    return snapshot


def refused(result) -> list[str]:
    return [finding.text for finding in result.findings if finding.variant == Rule.LEAN_WRITE]


@pytest.mark.parametrize(
    ("text", "question", "expected"),
    [
        ("Should ogy find its new place?", True, 0),
        ("Take all four conditions.", False, 0),
        ("Yes. And more.", False, 1),
        (LONG, False, 1),
        ("Use `ogy put` now.", False, 1),
        ("Set decision/lean-language first.", False, 1),
        ("Edit src/ogy/x.py first.", False, 1),
        ("Run just check first.", False, 1),
        ("Should it ship? — Merged rule: ships.", True, 1),
    ],
)
def test_problems(text, question, expected):
    assert len(problems(text, question=question)) == expected


def test_a_changed_long_question_is_refused():
    assert refused(patch(shop(), "decision/ask", {"says": LONG[:-1] + "?"}))


def test_a_changed_label_with_two_sentences_is_refused():
    options: list[Value] = [{"id": "o0", "label": "Yes. Always."}, {"id": "o1", "label": "No."}]
    assert refused(patch(shop(), "decision/ask", {"options": options}))


def test_a_backticked_headline_is_refused():
    assert refused(patch(shop(), "decision/ask", {"says": "Should `ogy put` ship?"}))


def test_a_two_text_question_is_refused():
    assert refused(patch(shop(), "decision/ask", {"says": "Should it ship? — Merged rule: it ships."}))


def test_a_new_decision_is_checked_too():
    fields: Value = {
        "area": "shop",
        "because": ["pain/slip"],
        "says": "Should `x` ship?",
        "options": [{"id": "a", "label": "Yes."}, {"id": "b", "label": "No."}],
    }
    assert refused(create(shop(), "decision/fresh", fields))


def test_a_clean_change_passes():
    assert not refused(patch(shop(), "decision/ask", {"says": "Should it ship today?"}))


def test_text_the_batch_leaves_alone_is_never_refused():
    snapshot = shop(says="Should `x` ship? " + LONG, labels=("Yes. Always.", "No."))
    result = patch(snapshot, "decision/ask", {"because": ["pain/slip"], "proposal": {"why": "w", "heard": "h"}})
    assert not refused(result)


def test_check_lists_existing_text_as_hints_and_does_not_block():
    findings = [
        finding for finding in check(shop(says=LONG[:-1] + "?", labels=("Yes. Always.", "No."))) if finding.variant == Rule.LEAN_TEXT
    ]
    assert len(findings) == 2
    assert all(finding.hint for finding in findings)


def test_a_filler_phrase_prints_a_hint_and_refuses_nothing():
    result = patch(shop(), "decision/ask", {"says": "Should it ship in order to learn?"})
    assert [finding for finding in result.findings if finding.variant == Rule.FILLER_PHRASE]
    assert not refused(result)
    assert result.snapshot is not None
