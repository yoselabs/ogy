"""`ogy resolve` reads the open choices and settles them all from one file, one sealed event per call
(decision/resolve-history-fork, decision/settle-each-change); each known clash of the trials: test_v3_resolve_cases."""

from __future__ import annotations

from shutil import copytree
from typing import cast

import any_yaml
import pytest
from tests.events.settling import BEFORE, clash, offers, paths, settle, take
from tests.events.test_v3_concurrent_observers import answered_apart
from tests.events.test_v3_forks import merged_fork
from tests.write.test_v3_switches import choose
from tests.write.test_v3_switches_chain import patch
from tests.write.test_v3_switches_oracle import TARGET
from tests.write.test_v3_writer import contents

from ogy.adapters.cli import run
from ogy.check.checks import check
from ogy.effective.assignments import answer_states, effective_answers, prescriptions
from ogy.entries.model import Value, literal_data, record_data
from ogy.entries.rules import Rule
from ogy.events.history_events import new_event
from ogy.show.show_readback import readback_view
from ogy.storage.snapshot import load

DECISION = "decision/policy"
CARD = "decision/policy#answer"


def answers(root):
    return [answer.option.text("id") for answer in effective_answers(load(root))]


def resolves(root):
    return [event for event in load(root).history.events.values() if event.text("operation") == "resolve"]


@pytest.mark.parametrize("kept", ["omit", "apply", BEFORE])
def test_two_answers_to_one_card_end_by_either_or_neither_and_the_writes_resume(tmp_path, kept):
    root = merged_fork(tmp_path, "heads")
    before = load(root)
    found = offers(root)
    assert list(found) == [CARD]  # the field both options set alike follows the answer picked
    assert sorted(found[CARD]) == sorted(["omit", "apply", BEFORE])
    after = take(root, {CARD: kept})
    assert set(before.history.stored_events) < set(after.history.stored_events)  # what was dropped stays stored
    assert answers(root) == ([] if kept == BEFORE else [kept])
    state = answer_states(after)
    assert sorted(map(state, before.history.events.keys() & after.history.set_aside)) == ["set aside"] * (2 if kept == BEFORE else 1)
    assert {item.answer for item in prescriptions(after)} <= {answer.id for answer in effective_answers(after)}
    assert "set aside" in readback_view(after)
    assert not [finding for finding in check(after) if finding.variant == Rule.HISTORY_FORK or finding.category == "integrity"]
    assert choose(root, "apply" if kept != "apply" else "omit").can_save
    assert not load(root).errors


def test_the_event_records_each_question_what_was_shown_and_what_was_chosen(tmp_path):
    root = merged_fork(tmp_path, "heads")
    found = clash(root)
    take(root, {CARD: "apply"})
    [event] = resolves(root)
    assert event.text("by") == "owner" and event.text("where") == "test" and event.text("said")
    claim = event.child("resolve")
    assert claim.text("seen") == found.fingerprint
    choice, value = claim.records("choices")
    assert (value.text("target"), value.strings("field"), value.strings("set_aside")) == (TARGET, ["avoid"], [])
    assert (choice.text("target"), choice.strings("field")) == (DECISION, ["#answer"])
    shown = choice.records("shown")
    assert [option.text("id") for option in shown] == ["a", "b", "c"]
    assert sorted(len(option.strings("events")) for option in shown) == [0, 1, 1]
    chosen = next(option for option in shown if option.text("id") == choice.text("chosen"))
    assert set(choice.strings("set_aside")) == {name for option in shown for name in option.strings("events")} - set(
        chosen.strings("events")
    )


def test_reading_writes_nothing_and_the_command_settles_from_a_file(tmp_path, capsys):
    root = merged_fork(tmp_path, "successors")
    assert run(["check", str(root)]) == 1
    assert "ogy resolve <directory>" in capsys.readouterr().out
    saved = contents(root)
    assert run(["resolve", str(root)]) in {0, 1}
    printed = any_yaml.load_plain(capsys.readouterr().out.split("Nobody disagrees")[0].split("\n", 2)[2])
    shown = cast("dict[str, str]", printed)
    listed = cast("dict[str, list[dict[str, str]]]", printed)["choices"]
    assert contents(root) == saved
    request = {
        "seen": shown["fingerprint"],
        "by": "owner",
        "where": "test",
        "choices": [{"choice": item["id"], "option": "a", "said": "The first."} for item in listed if "when" not in item],
    }
    file = tmp_path / "choices.json"
    any_yaml.replace(file, request)
    assert run(["resolve", str(root), "--file", str(file)]) == 0, capsys.readouterr()
    out = capsys.readouterr().out
    assert "settled, 1 choices" in out and "next:" not in out, "outside a Git repository there is nothing to stage"
    assert not load(root).forks
    assert run(["resolve", str(root)]) == 0
    assert "nothing to resolve" in capsys.readouterr().out
    assert run(["resolve", str(root), "--file", str(file)]) == 3
    assert "stale seen" in capsys.readouterr().err


def test_two_settlements_made_apart_that_chose_alike_are_no_clash_and_unlike_ones_are_asked(tmp_path):
    root = merged_fork(tmp_path, "heads")
    alike, unlike = tmp_path / "alike" / "entries", tmp_path / "unlike" / "entries"
    copytree(root, alike)
    copytree(root, unlike)
    take(root, {CARD: "apply"})
    take(alike, {CARD: "apply"})
    take(unlike, {CARD: "omit"})
    other = tmp_path / "other" / "entries"
    copytree(root, other)
    copytree(alike / "history", other / "history", dirs_exist_ok=True)
    assert not load(other).forks and not load(other).errors
    assert answers(other) == ["apply"]
    copytree(unlike / "history", root / "history", dirs_exist_ok=True)
    merged = load(root)
    assert not merged.errors, merged.errors
    assert DECISION in merged.forks
    take(root, {question: ("omit" if question == CARD else values[0]) for question, values in offers(root).items()})
    assert answers(root) == ["omit"]
    assert choose(root, "apply").can_save
    assert not load(root).errors


@pytest.mark.parametrize("sets", [False, True], ids=["sets-nothing", "sets-a-value"])
@pytest.mark.parametrize("kept", ["once", "again"])
def test_a_side_that_answered_twice_can_lose_to_the_side_that_answered_once(tmp_path, sets, kept):
    """ogy-1co6u: the line that answered once records no content of the decision, and needs none."""
    answered_apart(tmp_path, ("apply", "omit"), ("third",), sets=sets)
    root = tmp_path / "entries"
    found = offers(root)
    wants = dict.fromkeys(found, BEFORE)
    wants[CARD] = "third" if kept == "once" else "omit"
    for picks in paths(clash(root)):
        copy = tmp_path / f"path-{'-'.join(picks.values())}" / "entries"
        copytree(root, copy)
        assert settle(copy, picks).can_save
    take(root, wants)
    assert answers(root) == [wants[CARD]]


def test_an_answer_that_also_set_a_value_is_asked_about_and_either_side_stands(tmp_path):
    root = merged_fork(tmp_path, "differ")
    assert CARD in offers(root)
    for number, picks in enumerate(paths(clash(root))):
        copy = tmp_path / f"path-{number}" / "entries"
        copytree(root, copy)
        result = settle(copy, picks)
        assert result.can_save, result.findings
        assert not load(copy).forks and not load(copy).errors


def test_the_answer_set_aside_reopens_its_card(tmp_path):
    root = merged_fork(tmp_path, "roots")
    lost = next(key for key, event in load(root).history.events.items() if event.text("operation") == "answer")
    found = offers(root)
    after = take(root, {question: (BEFORE if question == CARD else values[0]) for question, values in found.items()})
    assert after.history.set_aside <= {lost}
    assert not effective_answers(after) or after.history.set_aside == frozenset()


def kept_line(root, keep_first: bool):
    """A resolve as it was stored before the choices: one line kept, every change of the other set aside."""
    snapshot = load(root)
    tips = sorted(snapshot.forks[TARGET])
    keep, lost = (tips[0], tips[1]) if keep_first else (tips[1], tips[0])
    events = snapshot.history.events
    ref = events[keep].child("after").text(TARGET)
    data = {
        "operation": "resolve",
        "where": "old",
        "by": "owner",
        "before": {TARGET: ref},
        "after": {TARGET: ref},
        "base": {TARGET: events[keep].child("base").value(TARGET)},
        "follows": [{"event": tip, "target": TARGET} for tip in tips],
        "resolve": {"targets": [TARGET], "tips": tips, "keep": keep, "seen": "shown", "discarded": [lost]},
        "said": "Keep that line.",
    }
    identity, event = new_event(cast("dict[str, Value]", data))
    any_yaml.replace(root / "history" / "events" / f"{identity}.yml", literal_data(record_data(event)))
    return lost, snapshot.history.resolve(TARGET, ref, snapshot.entries)


@pytest.mark.parametrize("keep_first", [True, False])
def test_an_old_resolve_that_kept_one_line_still_reads(tmp_path, keep_first):
    root = merged_fork(tmp_path, "successors")
    patch(tmp_path / "session" / "entries", TARGET, {"avoid": ["creature"]})
    copytree(tmp_path / "session" / "entries" / "history", root / "history", dirs_exist_ok=True)
    snapshot = load(root)
    if len(snapshot.forks[TARGET]) != 2:
        root = merged_fork(tmp_path / "plain", "successors")
    lost, kept = kept_line(root, keep_first)
    live = root / "term" / "animal.yml"
    any_yaml.replace(live, literal_data(kept))
    after = load(root)
    assert not after.errors and not after.forks, (after.errors, after.forks)
    assert after.history.set_aside == {lost}
    patch(root, TARGET, {"says": "Written after an old resolve."})
    assert not load(root).forks


def test_a_value_no_recorded_version_holds_is_not_written_over(tmp_path):
    root = merged_fork(tmp_path, "successors")
    path = root / "term" / "animal.yml"
    path.write_text(path.read_text().replace("says: Independent.", "says: Typed by hand."))
    assert "Typed by hand." in path.read_text()
    saved = contents(root)
    with pytest.raises(ValueError, match="matches no version"):
        clash(root)
    assert contents(root) == saved


def test_a_settlement_records_who_made_it_as_an_answer_does(tmp_path, monkeypatch):
    root = merged_fork(tmp_path, "heads")
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "user.name")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "")
    found = clash(root)
    request = {"seen": found.fingerprint, "by": "owner", "choices": [{"choice": "1", "option": "a", "said": "The first."}]}
    file = tmp_path / "choices.json"
    any_yaml.replace(file, request)
    saved = contents(root)
    assert run(["resolve", str(root), "--file", str(file)]) == 3
    assert contents(root) == saved  # no name to record: nothing is written
    assert run(["resolve", str(root), "--file", str(file), "--name", "Ada Roe"]) == 0
    [event] = resolves(root)
    assert event.text("name") == "Ada Roe"
    assert not load(root).errors
