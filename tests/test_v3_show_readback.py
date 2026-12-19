"""show --view readback: every recorded answer with its paraphrase, speaker, delegation and note, from history alone (ogy-13eh)."""

from datetime import date

import pytest
from tests.test_v3_receipts import granted_shop, persist_snapshot
from tests.v3_records import record_answer

from ogy import show_readback
from ogy.cli import run
from ogy.history import History
from ogy.history_events import read_event, seal_answer
from ogy.model import record_data
from ogy.snapshot import load
lazy from ogy.model import Value


def reseal(snapshot, key: str, **changes: Value) -> None:
    """The recorded event again with other members, sealed again at the fixture boundary."""
    data = {member: value for member, value in record_data(snapshot.history.events[key]).items() if member != "binding"}
    event = read_event(key, seal_answer(key, {**data, **changes}))
    snapshot.history = History({**snapshot.history.events, key: event}, snapshot.history.content, snapshot.history.baseline)


DAY = date(2026, 12, 14)


@pytest.fixture(autouse=True)
def fixed_day(monkeypatch):
    """The answers below were recorded on DAY; the CLI reads the day from this function."""
    monkeypatch.setattr(show_readback, "current_day", lambda: DAY)


@pytest.fixture
def root(v3_root):
    """The owner allowed the agent to choose; the agent then chose, pending, in another session."""
    snapshot = granted_shop()
    reseal(snapshot, "permission", where="ai:claude/s1", said="Let the agent pick reversible changes.", note="Only while I am away.")
    record_answer(snapshot, "decision/policy", "three", identity="selected", pending=True)
    reseal(
        snapshot,
        "selected",
        where="ai:claude/s2",
        at="2026-12-14T13:00:00+00:00",
        by="agent",
        delegated="permission",
        said="Three days looks safer.",
    )
    persist_snapshot(v3_root, snapshot)
    assert not load(v3_root).errors
    return v3_root


def test_readback_lists_every_answer_with_speaker_paraphrase_delegation_and_note(root):
    text = show_readback.readback_view(load(root))
    assert text.splitlines()[0] == "Recorded today: 2 answers, 1 with a note"
    assert "2026-12-14T12:00:00+00:00 owner: decision/grant -> allow [effective]" in text
    assert "said: Let the agent pick reversible changes." in text
    assert "note: Only while I am away." in text
    assert "2026-12-14T13:00:00+00:00 agent: decision/policy -> three (" in text
    assert text.count("[pending]") == 1
    assert "delegated: permission" in text
    assert "where: ai:claude/s2" in text
    assert text.index("decision/grant") < text.index("decision/policy")
    assert "delegated" not in text.partition("2026-12-14T13:00")[0]
    assert "note" not in text.partition("2026-12-14T13:00")[2]


def test_readback_of_one_session_keeps_only_its_answers(root):
    text = show_readback.readback_view(load(root), "ai:claude/s2")
    assert text.splitlines()[0] == "Recorded today: 1 answers, 0 with a note"
    assert "Let the agent" not in text
    assert show_readback.readback_view(load(root), "ai:claude/none").splitlines() == ["Recorded today: 0 answers, 0 with a note"]


def test_readback_reads_history_alone_so_it_repeats_the_same(root):
    assert show_readback.readback_view(load(root)) == show_readback.readback_view(load(root))


def test_cli_readback_and_its_usage(root, capsys):
    assert run(["show", "--view", "readback", str(root), "--where", "ai:claude/s1"]) == 0
    assert "Recorded today: 1 answers, 1 with a note" in capsys.readouterr().out
    assert run(["show", "--view", "readback", str(root)]) == 0
    assert "Recorded today: 2 answers" in capsys.readouterr().out
    for argv in (
        ["show", "--view", "context", str(root), "--where", "x"],
        ["show", "--view", "readback", str(root), "--where", ""],
        ["show", "--view", "readback", "decision/policy", str(root)],
    ):
        with pytest.raises(SystemExit) as stopped:
            run(argv)
        assert stopped.value.code == 2
    capsys.readouterr()


@pytest.mark.parametrize(
    "option",
    [
        ["--view", "context", "--view", "diff"],
        ["--view", "diff", "--against", "HEAD", "--against", "HEAD~1"],
        ["--view", "readback", "--where", "a", "--where", "b"],
    ],
)
def test_a_repeated_show_option_is_a_usage_error_of_show(tmp_path, capsys, option):
    with pytest.raises(SystemExit) as refused:
        run(["show", str(tmp_path), *option])
    assert refused.value.code == 2
    err = capsys.readouterr().err
    assert "was given twice" in err
    assert err.startswith("usage: ogy show")


def test_a_show_usage_error_prints_the_show_usage_not_the_root_usage(tmp_path, capsys):
    with pytest.raises(SystemExit) as refused:
        run(["show", str(tmp_path), "--view", "diff"])
    assert refused.value.code == 2
    assert capsys.readouterr().err.startswith("usage: ogy show")


def test_readback_counts_and_lists_only_the_answers_of_the_day(root):
    """A day with no answers prints zero; the next day sees the later answer alone; no cumulative figure is printed."""
    before = show_readback.readback_view(load(root), today=date(2026, 12, 13))
    assert before == "Recorded today: 0 answers, 0 with a note\n"
    later = show_readback.readback_view(load(root), today=date(2026, 12, 14))
    assert later.splitlines()[0] == "Recorded today: 2 answers, 1 with a note"
    snapshot = load(root)
    reseal(snapshot, "selected", at="2026-12-15T09:00:00+00:00")
    text = show_readback.readback_view(snapshot, today=date(2026, 12, 15))
    assert text.splitlines()[0] == "Recorded today: 1 answers, 0 with a note"
    assert "decision/grant" not in text
    assert "Recorded:" not in text
