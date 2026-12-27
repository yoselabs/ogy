"""A no-effect answer follows earlier unbased events on its decision instead of forking (ogy-3d16l)."""

from shutil import copytree

from tests.events.test_v3_base_evidence import seed
from tests.write.test_v3_switches import choose
from tests.write.test_v3_switches_chain import patch

from ogy.events.history_chain import head
from ogy.storage.snapshot import load

DECISION = "decision/policy"


def lose_option(root):
    patch(root, DECISION, {"options": [{"id": "apply", "sets": {"term/animal": {"says": "Chosen."}}}, {"id": "omit"}, {"id": "extra"}]})
    patch(root, DECISION, {"options": [{"id": "apply", "sets": {"term/animal": {"says": "Chosen."}}}, {"id": "omit"}]})


def test_no_effect_answer_after_unbased_history_is_not_a_fork(tmp_path):
    root = tmp_path / "entries"
    seed(root, {})
    lose_option(root)
    unbased = set(load(root).history.events)
    assert head(load(root).history.ledger({}), DECISION) is None
    result = choose(root, "omit")
    assert result.can_save, result.findings
    snapshot = load(root)
    assert not snapshot.errors
    assert not snapshot.forks
    current = head(snapshot.history.ledger({}), DECISION)
    assert current is not None
    event = snapshot.history.events[current[0][0]]
    assert {edge.text("event") for edge in event.records("follows")} >= unbased


def test_two_answers_to_one_unanswered_base_still_fork(tmp_path):
    root, session = tmp_path / "entries", tmp_path / "session" / "entries"
    effect = {"avoid": ["beast"]}
    seed(root, {}, effect)
    patch(root, DECISION, {"options": [{"id": option, "sets": {"term/animal": effect}} for option in ("apply", "omit")]})
    copytree(root, session)
    assert choose(root, "omit").can_save
    assert choose(session, "apply").can_save
    copytree(session / "history", root / "history", dirs_exist_ok=True)
    assert "term/animal" in load(root).forks
