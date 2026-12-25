"""One resolve command ends a single-target fork by the owner's choice of line (decision/resolve-history-fork, slice 1)."""

from shutil import copytree

import pytest
from tests.events.test_v3_forks import merged_fork
from tests.write.test_v3_switches import choose
from tests.write.test_v3_switches_chain import patch
from tests.write.test_v3_switches_oracle import TARGET
from tests.write.test_v3_writer import contents

from ogy.adapters.cli import run
from ogy.check.checks import check
from ogy.entries.forks import fork_seen
from ogy.entries.model import record_data
from ogy.entries.rules import Rule
from ogy.events.history_chain import chain_shape, head
from ogy.storage.snapshot import load
from ogy.write.resolve import resolve_fork


def tips(snapshot):
    return sorted(chain_shape(snapshot.history.events, TARGET).tips)


def seen(snapshot):
    return fork_seen(TARGET, snapshot.forks[TARGET])


def resolve(root, keep, *, shown=None, by="owner"):
    snapshot = load(root)
    return resolve_fork(root, TARGET, keep, shown or seen(snapshot), said="Keep that line.", where="test", by=by)


def operation(snapshot, key):
    return snapshot.history.events[key].text("operation")


@pytest.mark.parametrize("which", [0, 1])
def test_a_fork_of_successors_ends_by_either_choice_and_the_writes_resume(tmp_path, which):
    root = merged_fork(tmp_path, "successors")
    before = load(root)
    keep = tips(before)[which]
    result = resolve(root, keep)
    assert result.can_save, result.findings
    after = load(root)
    assert not after.errors, after.errors
    assert not after.forks
    assert not [finding for finding in check(after) if finding.variant == Rule.HISTORY_FORK]
    assert set(before.history.stored_events) < set(after.history.stored_events)  # the other line stays stored
    joined = head(after.history.events, TARGET)
    assert joined is not None
    key = joined[0]
    event = after.history.events[key]
    assert event.text("operation") == "resolve" and event.text("by") == "owner"
    assert event.child("resolve").text("keep") == keep
    patch(root, TARGET, {"says": "Edited after the resolve."})
    assert not load(root).forks
    assert choose(root, "apply").can_save
    assert not load(root).errors


def test_a_stale_fingerprint_changes_nothing(tmp_path):
    root = merged_fork(tmp_path, "successors")
    snapshot = load(root)
    saved = contents(root)
    for shown in ("not-what-was-shown", fork_seen(TARGET, snapshot.forks[TARGET][:1])):
        result = resolve(root, tips(snapshot)[0], shown=shown)
        assert not result.can_save
        assert "stale --seen" in result.findings[0].text
        assert contents(root) == saved


def test_only_the_owner_resolves_and_only_a_competing_tip_is_kept(tmp_path):
    root = merged_fork(tmp_path, "successors")
    snapshot = load(root)
    saved = contents(root)
    agent = resolve(root, tips(snapshot)[0], by="agent")
    assert not agent.can_save and "--by owner" in agent.findings[0].text
    elsewhere = resolve(root, next(key for key in snapshot.history.events if key not in tips(snapshot)))
    assert not elsewhere.can_save and tips(snapshot)[0] in elsewhere.findings[0].text
    assert contents(root) == saved


def test_a_line_holding_an_answer_is_not_set_aside_here(tmp_path):
    root = merged_fork(tmp_path, "roots")
    snapshot = load(root)
    answer = next(key for key in tips(snapshot) if operation(snapshot, key) == "answer")
    put = next(key for key in tips(snapshot) if key != answer)
    saved = contents(root)
    refused = resolve(root, put)
    assert not refused.can_save
    assert "answer" in refused.findings[0].text and answer in refused.findings[0].text
    assert contents(root) == saved
    assert resolve(root, answer).can_save  # the put line is set aside; the assent stays
    assert not load(root).forks


def test_competing_answers_are_listed_as_not_yet_resolvable(tmp_path):
    root = merged_fork(tmp_path, "heads")
    snapshot = load(root)
    assert TARGET in snapshot.forks
    saved = contents(root)
    result = resolve(root, tips(snapshot)[0])
    assert not result.can_save
    assert contents(root) == saved


def test_two_resolutions_made_apart_are_a_readable_fork_the_owner_resolves_again(tmp_path):
    root = merged_fork(tmp_path, "successors")
    session = tmp_path / "other" / "entries"
    copytree(root, session)
    first, second = tips(load(root))
    assert resolve(root, first).can_save
    assert resolve(session, second).can_save
    copytree(session / "history", root / "history", dirs_exist_ok=True)
    merged = load(root)
    assert not merged.errors, merged.errors
    assert TARGET in merged.forks
    chosen = next(key for key in tips(merged) if merged.history.events[key].child("resolve").text("keep") == second)
    assert resolve(root, chosen).can_save
    final = load(root)
    assert not final.errors and not final.forks
    assert choose(root, "apply").can_save


def test_the_command_prints_the_fingerprint_and_records_the_choice(tmp_path, capsys):
    root = merged_fork(tmp_path, "successors")
    assert run(["check", str(root)]) == 0
    printed = capsys.readouterr().out
    shown = seen(load(root))
    assert f"seen {shown}" in printed
    keep = tips(load(root))[0]
    flags = ["--keep", keep, "--said", "Keep that line.", "--where", "test"]
    assert run(["resolve", str(root), TARGET, *flags, "--seen", "wrong", "--by", "owner"]) == 3
    assert "stale" in capsys.readouterr().err
    assert run(["resolve", str(root), TARGET, *flags, "--seen", shown]) == 3  # no --by: the agent
    assert "--by owner" in capsys.readouterr().err
    assert run(["resolve", str(root), TARGET, *flags, "--seen", shown, "--by", "owner"]) == 0
    assert f"resolved {TARGET}" in capsys.readouterr().out
    assert not load(root).forks
    events = [record_data(event) for event in load(root).history.events.values() if event.text("operation") == "resolve"]
    assert len(events) == 1 and events[0]["binding"]
