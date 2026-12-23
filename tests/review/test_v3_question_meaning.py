"""A reason is not the question: `because` changes leave an answered card closed; the question's words reopen it."""

import pytest
from tests.review.test_v3_history_review import account, seed

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Value, record_data
from ogy.review.review_history import review_changes
from ogy.storage.snapshot import load
from ogy.storage.storage import read_baseline
from ogy.write.writer import save_batch


def answered(root):
    seed(root)
    baseline = read_baseline(root)
    event = account(baseline.snapshot)
    assert save_batch(root, baseline, {"members": [], "inspection": {}}, events={"approved": event}).can_save


def rewrite(root, **fields):
    baseline = read_baseline(root)
    seen = fingerprint(record_data(baseline.snapshot.entries["decision/policy"]))
    batch: Value = {
        "members": [{"address": "decision/policy", "patch": fields}],
        "inspection": {"targets": [{"address": "decision/policy", "seen": seen}]},
    }
    result = save_batch(root, baseline, batch)
    assert result.can_save, result.findings


def reasons(root):
    snapshot = load(root)
    return review_changes(snapshot, "decision/policy")


@pytest.mark.parametrize("because", [["pain/need", "area/work"], []])
def test_changing_because_leaves_the_answered_card_closed(tmp_path, because):
    root = tmp_path / "entries"
    answered(root)
    assert reasons(root) == ()
    rewrite(root, because=because)
    assert not any("question meaning" in text for text in reasons(root)), reasons(root)


@pytest.mark.parametrize(
    "change",
    [{"says": "Which hold policy?"}, {"options": [{"id": "five", "label": "Five", "sets": {"parameter/duration": {"value": 5}}}]}],
)
def test_changing_says_or_options_reopens_the_answered_card(tmp_path, change):
    root = tmp_path / "entries"
    answered(root)
    rewrite(root, **change)
    assert any("question meaning differs" in text for text in reasons(root)), reasons(root)


def test_repointing_src_on_an_answered_decision_leaves_the_card_closed(tmp_path):
    root = tmp_path / "entries"
    answered(root)
    rewrite(root, src=[{"location": "one.py"}])
    rewrite(root, src=[{"location": "two.py"}])
    assert reasons(root) == (), reasons(root)


def rewrite_target(root, **fields):
    baseline = read_baseline(root)
    seen = fingerprint(record_data(baseline.snapshot.entries["parameter/duration"]))
    batch: Value = {
        "members": [{"address": "parameter/duration", "patch": fields}],
        "inspection": {"targets": [{"address": "parameter/duration", "seen": seen}]},
    }
    result = save_batch(root, baseline, batch)
    assert result.can_save, result.findings


def test_a_reason_added_to_a_cited_target_leaves_the_answered_card_closed(tmp_path):
    root = tmp_path / "entries"
    answered(root)
    rewrite_target(root, because=["pain/need"])
    assert reasons(root) == (), reasons(root)


def test_a_changed_says_on_a_cited_target_reopens_the_answered_card(tmp_path):
    root = tmp_path / "entries"
    answered(root)
    rewrite_target(root, says="How long a hold lasts.", because=["pain/need"])
    assert any("parameter/duration changed since" in text for text in reasons(root)), reasons(root)


def test_repointing_src_on_a_cited_target_leaves_the_answered_card_closed(tmp_path):
    root = tmp_path / "entries"
    answered(root)
    rewrite_target(root, src=[{"location": "one.py"}])
    assert reasons(root) == (), reasons(root)
    rewrite_target(root, src=[{"location": "two.py"}])
    assert reasons(root) == (), reasons(root)


def test_a_changed_says_beside_a_src_change_on_a_cited_target_reopens(tmp_path):
    root = tmp_path / "entries"
    answered(root)
    rewrite_target(root, says="How long a hold lasts.", src=[{"location": "one.py"}])
    assert any("parameter/duration changed since" in text for text in reasons(root)), reasons(root)
