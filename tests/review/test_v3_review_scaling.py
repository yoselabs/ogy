"""ogy-tad58: review of a base with many questions computes the whole-base facts once, not once per decision.

The converted own base (676 entries, 179 effective answers) took 25+ minutes: each decision recomputed the work list and the effective
snapshot, and every projection re-indexed every entry. The bounds count work, so a loaded machine cannot fail them.
"""

from tests.check.test_v3_check_scaling import grown_shop
from tests.review.test_v3_receipts import persist_snapshot

from ogy.adapters.cli import run
from ogy.review import review_history
from ogy.review.review_history import review_selection
from ogy.storage.snapshot import Snapshot

PAIRS = 40


def counted(monkeypatch, module, name: str) -> list[int]:
    calls: list[int] = []
    original = getattr(module, name)
    monkeypatch.setattr(module, name, lambda *args, **kwargs: (calls.append(1), original(*args, **kwargs))[1])
    return calls


def test_selection_computes_whole_base_facts_once(monkeypatch):
    """However many decisions are scanned, the work list, effective answers and active snapshot are each built once."""
    snapshot = grown_shop(PAIRS)
    decisions = sum(entry.text("kind") == "decision" for entry in snapshot.entries.values())
    assert decisions > PAIRS
    work = counted(monkeypatch, review_history, "decision_work")
    answers = counted(monkeypatch, review_history, "effective_answers")
    active = counted(monkeypatch, review_history, "effective_snapshot")
    review_selection(snapshot)
    assert (len(work), len(answers), len(active)) == (1, 1, 1)


def test_review_indexes_only_what_a_projection_changes(tmp_path, monkeypatch, capsys):
    """Projections inside review reuse the loaded index: entries added stay a small multiple of the base, not options times entries."""
    root = tmp_path / "entries"
    snapshot = grown_shop(PAIRS)
    persist_snapshot(root, snapshot)
    added = counted(monkeypatch, Snapshot, "add")
    assert run(["review", str(root)]) == 0
    capsys.readouterr()
    entries = len(snapshot.entries)
    options = sum(len(entry.options()) for entry in snapshot.entries.values())
    assert len(added) <= 3 * entries + 4 * options


def test_show_indexes_only_what_a_projection_changes(tmp_path, monkeypatch, capsys):
    """Showing one entry reuses the loaded index and replays only answers that set something: work stays near the size of the base."""
    root = tmp_path / "entries"
    snapshot = grown_shop(PAIRS)
    persist_snapshot(root, snapshot)
    added = counted(monkeypatch, Snapshot, "add")
    assert run(["show", "decision/hold-policy", str(root)]) in {0, 4}
    capsys.readouterr()
    entries = len(snapshot.entries)
    options = sum(len(entry.options()) for entry in snapshot.entries.values())
    assert len(added) <= 3 * entries + 4 * options
