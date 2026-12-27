"""A check projects the same entries many times: the history widened for them is built once, and checked without repeats."""

from collections import Counter

import pytest
from tests.effective.test_v3_effective_history import reviewed_shop
from tests.events.test_v3_base_evidence import seed
from tests.events.test_v3_forks import merged_fork
from tests.write.test_v3_switches import choose

from ogy.events import history, history_chain, history_index, receipt_records
from ogy.events.history import History, validate_history
from ogy.storage.snapshot import load


def counted(monkeypatch, module, name, key):
    calls, real = Counter(), getattr(module, name)

    def counting(*args, **kwargs):
        calls[key(*args)] += 1
        return real(*args, **kwargs)

    monkeypatch.setattr(module, name, counting)
    return calls


def test_one_load_works_each_thing_out_once(tmp_path, monkeypatch):
    """Given a history of puts and answers, when it is loaded and its chain heads are asked for, then each event and content file is
    read once, one index is built, and each entry's chain and each reviewed card are worked out once."""
    root = tmp_path / "entries"
    seed(root, {})
    for option in ("apply", "omit", "apply"):
        assert choose(root, option).can_save
    decoded = counted(monkeypatch, history, "read_event", lambda identity, _: identity)
    reread = counted(monkeypatch, history_index, "read_event", lambda identity, _: identity)
    content = counted(monkeypatch, history, "read_content", lambda identity, _: identity)
    indexes = counted(monkeypatch, history, "index_history", lambda *_: "index")
    shapes = counted(monkeypatch, history_chain, "shaped", lambda _events, _named, target: target)
    beside = counted(monkeypatch, history_chain, "beside_chain", lambda _, target: target)
    cards = counted(monkeypatch, receipt_records, "card_fingerprint", lambda header, card, lines: (header, card, str(lines)))
    snapshot = load(root)
    assert not snapshot.errors
    for target in ("decision/policy", "decision/policy", *snapshot.entries):
        snapshot.history.head(target, snapshot.entries)
    assert decoded.keys() == snapshot.history.events.keys()
    assert not reread
    assert content.keys() == snapshot.history.content.keys()
    assert indexes == {"index": 1}
    for calls in (decoded, content, shapes, beside, cards):
        assert calls
        assert set(calls.values()) == {1}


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


def findings(past, entries):
    """What the history check says: the forks or the refusal, and every entry's chain head."""
    forks = {}
    try:
        validate_history(past, entries, forks=forks)
    except ValueError as error:
        return str(error)
    heads = {}
    for target in sorted(entries):
        try:
            heads[target] = past.head(target, entries)
        except ValueError as error:
            heads[target] = str(error)
    return forks, heads


@pytest.mark.parametrize("variant", ["heads", "roots", "successors", "decisions", "differ"])
def test_a_used_history_finds_what_a_fresh_one_finds(tmp_path, variant):
    """Given a forked history that was loaded and worked on, when it is checked again, then it says what a fresh one says."""
    snapshot = load(merged_fork(tmp_path, variant))
    used = snapshot.history
    fresh = History(used.stored_events, used.stored_content, used.baseline)
    assert findings(used, snapshot.entries) == findings(fresh, snapshot.entries)
