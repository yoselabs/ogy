"""decision/context-reading-is-bounded: one check bounds the words of the whole `show --view context` output (ogy-046k5)."""

from ogy.check import context_budget
from ogy.check.checks import check
from ogy.check.context_budget import context_text, context_words
from ogy.entries.model import Record
from ogy.entries.rules import Rule
from ogy.storage.snapshot import Context, Snapshot


def base(terms=1):
    snapshot = Snapshot(context=Context(constitution="area/rules"))
    snapshot.add(Record({"kind": "area", "id": "rules", "says": "The rules."}))
    for index in range(terms):
        snapshot.add(Record({"kind": "term", "id": f"t{index}", "says": "one two three four five"}))
    return snapshot


def over(snapshot):
    return [finding for finding in check(snapshot) if finding.variant == Rule.CONTEXT_BUDGET]


def test_words_count_the_whole_printed_context_with_a_fixed_work_line():
    snapshot = base()
    text = context_text(snapshot, "x: 1")
    assert "glossary:" in text
    assert "t0: one two three four five" in text
    assert context_words(snapshot) == len(context_text(snapshot, context_budget.WORK_PLACEHOLDER).split())


def test_each_glossary_term_adds_to_the_count():
    assert context_words(base(5)) > context_words(base(1))


def test_check_reports_a_repair_only_above_the_budget(monkeypatch):
    snapshot = base(3)
    monkeypatch.setattr(context_budget, "MAX_CONTEXT_WORDS", context_words(snapshot))
    assert not over(snapshot)
    monkeypatch.setattr(context_budget, "MAX_CONTEXT_WORDS", context_words(snapshot) - 1)
    findings = over(snapshot)
    assert len(findings) == 1
    assert findings[0].variant.blocking
    assert "over the budget" in findings[0].text
