"""Concurrent observations and independent edits merge without a fork (ogy-8pdmr, ogy-nkhbg)."""

from shutil import copytree

import any_yaml
from tests.events.test_v3_base_evidence import seed
from tests.events.test_v3_forks import merged_fork
from tests.write.test_v3_switches import choose
from tests.write.test_v3_switches_chain import patch
from tests.write.test_v3_switches_oracle import TARGET, ask

from ogy.entries.model import record_data
from ogy.review.review_output import show_review
from ogy.storage.snapshot import load


def merge(root, session):
    copytree(session / "history", root / "history", dirs_exist_ok=True)
    return load(root)


def test_pending_observation_beside_an_independent_put_merges_readable(tmp_path):
    root, session = tmp_path / "entries", tmp_path / "session" / "entries"
    seed(root, {})
    copytree(root, session)
    assert ask(session, "apply", pending=True).can_save
    patch(root, TARGET, {"avoid": ["beast"]})
    snapshot = merge(root, session)
    assert not snapshot.errors, snapshot.errors
    assert choose(root, "apply").can_save
    assert not load(root).errors


def test_pending_observation_beside_an_activation_merges_readable(tmp_path):
    root, session = tmp_path / "entries", tmp_path / "session" / "entries"
    seed(root, {})
    copytree(root, session)
    assert ask(session, "apply", pending=True).can_save
    assert choose(root, "apply").can_save
    snapshot = merge(root, session)
    assert not snapshot.errors, snapshot.errors
    # Two answers to one unanswered decision are a real fork; the target they both set is not.
    assert set(snapshot.forks) <= {"decision/policy"}


def test_confirmation_beside_an_edit_of_the_target_does_not_fork(tmp_path):
    root, session = tmp_path / "entries", tmp_path / "session" / "entries"
    seed(root, {})
    patch(root, TARGET, {"avoid": ["first"]})
    assert choose(root, "apply").can_save
    copytree(root, session)
    assert choose(session, "apply").can_save
    patch(root, TARGET, {"avoid": ["second"]})
    snapshot = merge(root, session)
    assert not snapshot.errors, snapshot.errors
    assert not snapshot.forks
    assert snapshot.entries[TARGET].value("avoid") == ["second"]
    confirmations = [event for event in snapshot.history.events.values() if event.text("operation") == "answer"]
    assert len(confirmations) == 2
    assert choose(root, "omit").can_save
    assert not load(root).forks


def test_pending_observation_beside_an_edit_of_the_target_does_not_fork(tmp_path):
    root, session = tmp_path / "entries", tmp_path / "session" / "entries"
    seed(root, {})
    patch(root, TARGET, {"avoid": ["first"]})
    assert choose(root, "apply").can_save
    copytree(root, session)
    assert ask(session, "omit", pending=True).can_save
    patch(root, TARGET, {"avoid": ["second"]})
    snapshot = merge(root, session)
    assert not snapshot.errors, snapshot.errors
    assert not snapshot.forks


def test_a_fork_beside_a_hard_history_error_keeps_no_forks(tmp_path):
    root = merged_fork(tmp_path, "successors")
    key, event = next((key, event) for key, event in load(root).history.events.items() if event.records("follows"))
    data = record_data(event)
    data.pop("base")
    data.pop("follows")
    any_yaml.replace(root / f"history/events/{key}.yml", data)
    snapshot = load(root)
    assert any("missing its base" in error.text for error in snapshot.errors)
    assert not snapshot.forks
    assert "fork" not in str(show_review(snapshot, TARGET))
