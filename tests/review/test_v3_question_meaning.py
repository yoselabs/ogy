"""A reason is not the question: `because` changes leave an answered card closed; the question's words reopen it."""

from pathlib import Path
from typing import cast

import any_yaml
import pytest
from tests.review.test_v3_history_review import account, seed

from ogy.adapters.cli import run
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Value, record_data
from ogy.events.history_events import seal_answer
from ogy.review.review_history import reason_only_change, review_changes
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


def answered_citing_need(root):
    seed(root)
    baseline = read_baseline(root)
    seen = fingerprint(record_data(baseline.snapshot.entries["decision/policy"]))
    other: Value = {"area": "work", "options": [{"id": "keep"}]}
    batch: Value = {
        "members": [{"address": "decision/policy", "patch": {"applies_to": ["pain/need"]}}, {"address": "decision/other", "create": other}],
        "inspection": {"targets": [{"address": "decision/policy", "seen": seen}], "absent": ["decision/other"]},
    }
    assert save_batch(root, baseline, batch).can_save
    baseline = read_baseline(root)
    event: dict[str, Value] = account(baseline.snapshot)
    assert "pain/need" not in cast("dict[str, Value]", event["before"])  # the answer wrote nothing of the cited entry: no stored image
    # Another decision's answer did write it, so its old form is retained content.
    need = fingerprint(record_data(baseline.snapshot.entries["pain/need"]))
    earlier: dict[str, Value] = dict(
        account(baseline.snapshot, identity="earlier", decision="decision/other", chose="keep", include_duration=False)
    )
    held: dict[str, Value] = {"decision/other": fingerprint(record_data(baseline.snapshot.entries["decision/other"])), "pain/need": need}
    earlier = {**earlier, "before": held, "after": dict(held)}
    earlier.pop("binding")
    events: dict[str, Value] = {"approved": event, "earlier": seal_answer("earlier", earlier)}
    result = save_batch(root, baseline, {"members": [], "inspection": {}}, events=events)
    assert result.can_save, result.findings


def rewrite_need(root, **fields):
    baseline = read_baseline(root)
    seen = fingerprint(record_data(baseline.snapshot.entries["pain/need"]))
    batch: Value = {
        "members": [{"address": "pain/need", "patch": fields}],
        "inspection": {"targets": [{"address": "pain/need", "seen": seen}]},
    }
    assert save_batch(root, baseline, batch).can_save


def test_src_on_an_entry_the_answer_only_cites_leaves_the_card_closed(tmp_path):
    root = tmp_path / "entries"
    answered_citing_need(root)
    assert reasons(root) == (), reasons(root)
    rewrite_need(root, src=[{"location": "one.py"}])
    assert reasons(root) == (), reasons(root)


def test_says_on_an_entry_the_answer_only_cites_reopens_the_card(tmp_path):
    root = tmp_path / "entries"
    answered_citing_need(root)
    rewrite_need(root, says="Need a different hold policy.", src=[{"location": "one.py"}])
    assert any("pain/need changed since" in text for text in reasons(root)), reasons(root)


def test_a_cited_entry_whose_receipt_form_is_not_stored_reopens_the_card(tmp_path):
    root = tmp_path / "entries"
    answered_citing_need(root)
    snapshot = load(root)
    event = snapshot.history.events["approved"]
    assert not reason_only_change(snapshot, event, "pain/need", "0" * 64, dict(snapshot.entries["pain/need"].data))


def preview(tmp_path, root, capsys, **fields):
    seen = fingerprint(record_data(load(root).entries["decision/policy"]))
    batch = {
        "members": [{"address": "decision/policy", "patch": fields}],
        "inspection": {"targets": [{"address": "decision/policy", "seen": seen}]},
    }
    file = Path(tmp_path) / "batch.yml"
    any_yaml.replace(file, batch)
    capsys.readouterr()
    assert run(["put", str(root), "--file", str(file), "--preview"]) == 0
    return capsys.readouterr().out


def test_preview_names_the_answered_card_and_member_it_would_reopen(tmp_path, capsys):
    root = tmp_path / "entries"
    answered(root)
    out = preview(tmp_path, root, capsys, says="Which hold policy?")
    assert "reopens decision/policy by decision/policy patch: question meaning differs from approved" in out
    assert not reasons(root)  # a preview saves nothing


def test_preview_of_a_batch_that_reopens_nothing_prints_no_reopened_line(tmp_path, capsys):
    root = tmp_path / "entries"
    answered(root)
    assert "reopens" not in preview(tmp_path, root, capsys, because=[])
