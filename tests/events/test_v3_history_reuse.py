"""A check projects the same entries many times: the history widened for them is built once."""

from tests.effective.test_v3_effective_history import reviewed_shop

from ogy.events.history import History
from ogy.storage.snapshot import load


def test_the_same_live_entries_widen_a_history_once(tmp_path):
    """Given a history whose cited content is only live, widening it twice gives the same object with moves already applied."""
    root = tmp_path / "facts" / "entries"
    reviewed_shop(root)
    snapshot = load(root)
    bare = History(snapshot.history.stored_events, {})
    moved = bare.events
    wide = bare.reviewed(snapshot.entries)
    assert wide is not bare
    assert bare.reviewed(snapshot.entries) is wide
    assert wide.events is moved
