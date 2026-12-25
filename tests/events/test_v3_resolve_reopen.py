"""A resolve may drop a card's only answer: the card reopens, and the entry is written from the kept line
(decision/resolve-discard-only-answer = reopen-card)."""

from __future__ import annotations

import os
from shutil import copytree

import pytest
from git_porcelain import run_git
from tests.conftest import commit
from tests.events.test_v3_merge import TARGET, answer, base, edit, merged
from tests.write.test_v3_switches import choose
from tests.write.test_v3_writer import contents

from ogy.adapters.cli import run
from ogy.effective.assignments import answer_states, effective_answers
from ogy.entries.forks import fork_seen
from ogy.entries.model import record_data
from ogy.show.show_readback import readback_view
from ogy.storage.snapshot import load
from ogy.write.resolve import resolve_fork

CONFIRM = "decision/says-same"  # its option restates the value in force


def confirm(root):
    answer(root, "says-same")


def other_value(root):
    edit(root, {"says": "Other."})


def other_card(root):
    answer(root, "says")


def lines(root):
    """The fork's events: the answer to each card by its decision, a plain edit under "edit"."""
    snapshot = load(root)
    return {snapshot.history.events[key].child("choice").text("decision") or "edit": key for key in snapshot.forks[TARGET]}


def keep(root, key):
    snapshot = load(root)
    seen = fork_seen(TARGET, snapshot.forks[TARGET])
    return resolve_fork(root, TARGET, key, seen, said="Keep that line.", where="test", by="owner")


def says(root):
    return load(root).entries[TARGET].text("says")


def answered(root):
    return sorted(item.decision for item in effective_answers(load(root)))


def assert_settled(root, capsys, *, dropped):
    after = load(root)
    assert not after.errors, after.errors
    assert not after.forks
    assert run(["check", str(root)]) == 0, capsys.readouterr().out
    if dropped:
        key, decision = dropped
        assert answer_states(after)(key) == "set aside"
        assert key in after.history.stored_events
        assert "set aside" in readback_view(after)
        assert decision not in answered(root)
        capsys.readouterr()
        assert run(["review", str(root), "--cards", decision]) == 0
        assert "Display fingerprint" in capsys.readouterr().out
        assert run(["review", str(root)]) == 0
        assert decision in capsys.readouterr().out  # waiting for the owner again
        assert choose(root, "omit", decision=decision).can_save  # an option that sets the held field again is refused as any other is
        assert decision in answered(root)
    edit(root, {"facts": {"age": {"says": "Age in years."}}})
    assert not load(root).forks


@pytest.mark.parametrize("swapped", [False, True], ids=["confirmation-first", "edit-first"])
def test_keeping_the_edit_drops_the_confirmation_and_reopens_its_card(tmp_path, swapped, capsys):
    root = base(tmp_path)
    sides = (other_value, confirm) if swapped else (confirm, other_value)
    assert not merged(tmp_path, *sides)
    found = lines(root)
    result = keep(root, found["edit"])
    assert result.can_save, result.findings
    assert says(root) == "Other."
    assert_settled(root, capsys, dropped=(found[CONFIRM], CONFIRM))


@pytest.mark.parametrize("swapped", [False, True], ids=["confirmation-first", "edit-first"])
def test_keeping_the_confirmation_writes_the_entry_from_the_kept_version(tmp_path, swapped, capsys):
    root = base(tmp_path)
    sides = (other_value, confirm) if swapped else (confirm, other_value)
    assert not merged(tmp_path, *sides)
    assert says(root) == "Other."
    found = lines(root)
    result = keep(root, found[CONFIRM])
    assert result.can_save, result.findings
    assert says(root) == "Animal."
    assert answered(root) == [CONFIRM]
    assert_settled(root, capsys, dropped=None)


@pytest.mark.parametrize("kept", ["decision/says", CONFIRM])
def test_a_confirmation_against_another_cards_answer_ends_by_either_and_reopens_the_other(tmp_path, kept, capsys):
    root = base(tmp_path)
    assert not merged(tmp_path, confirm, other_card)
    found = lines(root)
    lost = CONFIRM if kept == "decision/says" else "decision/says"
    result = keep(root, found[kept])
    assert result.can_save, result.findings
    assert says(root) == ("A living one." if kept == "decision/says" else "Animal.")
    assert answered(root) == [kept]
    assert_settled(root, capsys, dropped=(found[lost], lost))


def test_the_answer_the_discarded_one_replaced_does_not_return(tmp_path):
    root = base(tmp_path)
    assert choose(root, "omit", decision=CONFIRM).can_save
    commit(tmp_path, "earlier answer")
    assert not merged(tmp_path, confirm, other_value)
    assert keep(root, lines(root)["edit"]).can_save
    assert answered(root) == []
    assert choose(root, "apply", decision=CONFIRM).can_save  # asked again, and answerable
    assert answered(root) == [CONFIRM]


@pytest.mark.parametrize("kept", ["edit", CONFIRM])
def test_a_side_that_wrote_again_is_kept_or_dropped_whole(tmp_path, kept, capsys):
    root = base(tmp_path)

    def confirm_then_write(there):
        confirm(there)
        edit(there, {"avoid": ["creature"]})

    assert not merged(tmp_path, confirm_then_write, other_value)
    snapshot = load(root)
    by_value = {
        snapshot.history.resolve(TARGET, snapshot.history.events[key].child("after").text(TARGET), snapshot.entries)["says"]: key
        for key in snapshot.forks[TARGET]
        if snapshot.history.events[key].text("operation") == "put"
    }
    key = by_value["Other." if kept == "edit" else "Animal."]
    result = keep(root, key)
    assert result.can_save, result.findings
    entry = load(root).entries[TARGET]
    assert (entry.text("says"), entry.strings("avoid")) == (("Other.", ["pet"]) if kept == "edit" else ("Animal.", ["creature"]))
    assert not load(root).errors
    assert run(["check", str(root)]) == 0, capsys.readouterr().out


@pytest.mark.parametrize("which", ["One.", "Other."])
def test_two_values_of_one_field_end_by_either_whichever_file_git_kept(tmp_path, which, capsys):
    root = base(tmp_path)
    assert merged(tmp_path, lambda r: edit(r, {"says": "One."}), lambda r: edit(r, {"says": "Other."}))
    run_git_ours(tmp_path)
    snapshot = load(root)
    by_value = {
        snapshot.history.resolve(TARGET, snapshot.history.events[key].child("after").text(TARGET), snapshot.entries)["says"]: key
        for key in snapshot.forks[TARGET]
    }
    result = keep(root, by_value[which])
    assert result.can_save, result.findings
    assert says(root) == which
    assert_settled(root, capsys, dropped=None)


@pytest.mark.parametrize("kept", ["edit", "decision/says"])
def test_an_edit_against_an_answer_setting_the_value_ends_by_either(tmp_path, kept, capsys):
    root = base(tmp_path)
    assert merged(tmp_path, other_card, other_value)
    run_git_ours(tmp_path)
    found = lines(root)
    result = keep(root, found[kept])
    assert result.can_save, result.findings
    assert says(root) == ("Other." if kept == "edit" else "A living one.")
    dropped = (found["decision/says"], "decision/says") if kept == "edit" else None
    assert_settled(root, capsys, dropped=dropped)


def test_a_hand_written_entry_is_not_written_over(tmp_path):
    root = base(tmp_path)
    assert not merged(tmp_path, confirm, other_value)
    path = root / "entries" / "term" / "animal.yml" if (root / "entries").exists() else root / "term" / "animal.yml"
    path.write_text(path.read_text().replace("Other.", "Typed by hand."))
    saved = contents(root)
    result = keep(root, lines(root)[CONFIRM])
    assert not result.can_save
    assert "matches no version" in result.findings[0].text, result.findings
    assert contents(root) == saved


def run_git_ours(repo):
    run_git(repo, "checkout", "-q", "--ours", "--", "entries/term/animal.yml", ambient=os.environ)
    run_git(repo, "add", "-A", ambient=os.environ)
    run_git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "--no-edit", "-q", ambient=os.environ)


def test_the_resolve_command_names_the_card_it_opens_again(tmp_path, capsys):
    root = base(tmp_path)
    assert not merged(tmp_path, confirm, other_value)
    snapshot = load(root)
    seen = fork_seen(TARGET, snapshot.forks[TARGET])
    args = ["resolve", str(root), TARGET, "--keep", lines(root)["edit"], "--seen", seen, "--said", "Keep the edit.", "--by", "owner"]
    assert run(args) == 0, capsys.readouterr().out
    assert f"open again, the only answer was set aside: {CONFIRM}" in capsys.readouterr().out


def test_a_side_that_wrote_after_the_clash_shows_its_later_write_in_the_fork(tmp_path):
    root = base(tmp_path)

    def value_then_another(there):
        other_value(there)
        edit(there, {"avoid": ["creature"]})

    assert not merged(tmp_path, confirm, value_then_another)
    snapshot = load(root)
    assert len(snapshot.forks[TARGET]) == 3  # the confirmation, the overruling write and what its side wrote next
    later = [key for key in snapshot.forks[TARGET] if "pet" not in str(record_data(snapshot.history.events[key]).get("base"))]
    assert len(later) == 1
    result = keep(root, later[0])
    assert result.can_save, result.findings
    entry = load(root).entries[TARGET]
    assert (entry.text("says"), entry.strings("avoid")) == ("Other.", ["creature"])
    assert answered(root) == []
    assert not load(root).errors


def branch(repo, name, start, *, merge=None, write=None):
    run_git(repo, "checkout", "-q", "-b", name, start, ambient=os.environ)
    if merge:
        run_git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "--no-edit", "-q", merge, ambient=os.environ)
    if write:
        write(repo / "entries")
        commit(repo, name)


def join(repo, into, other):
    run_git(repo, "checkout", "-q", into, ambient=os.environ)
    try:
        run_git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "--no-edit", "-q", other, ambient=os.environ)
    except Exception:  # noqa: BLE001 - git reports a conflict as a failed command
        run_git_ours(repo)


def test_a_third_line_that_merged_keeps_the_clash_unsettled_and_nothing_is_written(tmp_path):
    """A known limit (ogy-9x9wu): the kept file would drop the third branch's field, so resolve refuses."""
    root = base(tmp_path)
    assert not merged(tmp_path, confirm, other_value)
    branch(tmp_path, "carol", "main", write=lambda r: edit(r, {"facts": {"size": {"says": "Size."}}}))
    join(tmp_path, "alice", "carol")
    saved = contents(root)
    result = keep(root, lines(root)["edit"])
    assert not result.can_save
    assert "still forked after the choice" in result.findings[0].text, result.findings
    assert contents(root) == saved


@pytest.mark.parametrize("kept", ["decision/says", "decision/says-too"])
def test_two_cards_that_set_one_field_end_by_either_and_reopen_the_other(tmp_path, kept, capsys):
    root = base(tmp_path)
    assert merged(tmp_path, other_card, lambda r: answer(r, "says-too"))
    run_git_ours(tmp_path)
    found = lines(root)
    lost = "decision/says-too" if kept == "decision/says" else "decision/says"
    result = keep(root, found[kept])
    assert result.can_save, result.findings
    assert says(root) == ("A living one." if kept == "decision/says" else "A creature.")
    assert answered(root) == [kept]
    assert_settled(root, capsys, dropped=(found[lost], lost))


def leaving(root, value):
    """The fork's events that leave `value` in `says`."""
    snapshot = load(root)
    for key in snapshot.forks[TARGET]:
        event = snapshot.history.events[key]
        after = snapshot.history.resolve(TARGET, event.child("after").text(TARGET), snapshot.entries)
        if event.text("operation") in {"put", "resolve"} and after["says"] == value:
            yield key


def settled(tmp_path, key):
    """Resolve a copy of the repository by `key`: what the entry then says and how many events were set aside, or None."""
    name = f"{tmp_path.name}-{key}"
    copytree(tmp_path, tmp_path.parent / name)
    copy = tmp_path.parent / name / "entries"
    before = load(copy).history.set_aside
    if not keep(copy, key).can_save:
        return None
    after = load(copy)
    assert not after.errors and not after.forks
    entry = after.entries[TARGET]
    facts = entry.child("facts").data
    return entry.text("says"), facts.get("size", {}).get("says"), len(after.history.set_aside - before)


def outcomes(root, tmp_path):
    """What each event of the fork leaves when kept, without the events that are no competing tip."""
    found = (settled(tmp_path, key) for key in load(root).forks[TARGET])
    return sorted((item for item in found if item), key=str)


def size(text):
    return lambda root: edit(root, {"facts": {"size": {"says": text}}})


@pytest.mark.parametrize("value", ["E.", "F."])
def test_two_rewrites_after_one_unjoined_merge_end_by_either(tmp_path, value):
    root = base(tmp_path)
    assert not merged(tmp_path, lambda r: edit(r, {"says": "One."}), size("Size."))
    branch(tmp_path, "erin", "alice~1", merge="bob", write=lambda r: edit(r, {"says": "E."}))
    branch(tmp_path, "frank", "bob", merge="alice~1", write=lambda r: edit(r, {"says": "F."}))
    join(tmp_path, "erin", "frank")
    assert [item for item in outcomes(root, tmp_path) if item[0] == value] == [(value, "Size.", 1)]  # only the other rewrite goes


def test_a_third_rewrite_from_the_base_settles_only_with_a_loss(tmp_path):
    """Keeping any tip drops a field nobody else wrote: one line stays whole (ogy-9x9wu)."""
    root = base(tmp_path)
    assert not merged(tmp_path, lambda r: edit(r, {"says": "One."}), size("Size."))
    branch(tmp_path, "ivy", "alice~1", merge="bob")
    branch(tmp_path, "jon", "main", write=size("J."))
    join(tmp_path, "ivy", "jon")
    assert outcomes(root, tmp_path) == [
        ("Animal.", "J.", 2),  # jon's line: alice's "One." and bob's size are set aside
        ("Animal.", "Size.", 2),
        ("One.", None, 2),
    ]


@pytest.mark.parametrize("value", ["A.", "B."])
def test_a_settlement_merged_by_the_side_that_lost_and_wrote_on_ends_by_either_with_a_loss(tmp_path, value):
    root = base(tmp_path)
    assert merged(tmp_path, lambda r: edit(r, {"says": "A."}), lambda r: edit(r, {"says": "B."}))
    run_git_ours(tmp_path)
    assert keep(root, next(leaving(root, "A."))).can_save
    commit(tmp_path, "settled")
    run_git(tmp_path, "checkout", "-q", "bob", ambient=os.environ)
    size("Size.")(root)
    commit(tmp_path, "bob writes on")
    join(tmp_path, "bob", "alice")
    expected = {"A.": ("A.", None, 1), "B.": ("B.", "Size.", 2)}  # keeping the settlement drops bob's later size
    assert [item for item in outcomes(root, tmp_path) if item[0] == value] == [expected[value]]
