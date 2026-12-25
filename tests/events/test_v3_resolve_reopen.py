"""A resolve may drop a card's only answer: the card reopens, and the entry is written from the kept line
(decision/resolve-discard-only-answer = reopen-card)."""

from __future__ import annotations

import os
from shutil import copytree

import pytest
from git_porcelain import run_git
from tests.conftest import commit
from tests.events.test_v3_base_evidence import create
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


def test_a_side_that_wrote_again_is_dropped_only_when_nothing_of_it_would_be_lost_unasked(tmp_path, capsys):
    root = base(tmp_path)

    def confirm_then_write(there):
        confirm(there)
        edit(there, {"avoid": ["creature"]})

    assert not merged(tmp_path, confirm_then_write, other_value)
    by_value = {value: next(leaving(root, value)) for value in ("Other.", "Animal.")}
    saved = contents(root)
    refused = keep(root, by_value["Other."])
    assert not refused.can_save
    text = refused.findings[0].text
    assert 'term/animal avoid: from ["pet"] to ["creature"]' in text, text
    assert "undo the merge in Git" in text
    assert contents(root) == saved
    result = keep(root, by_value["Animal."])
    assert result.can_save, result.findings
    entry = load(root).entries[TARGET]
    assert (entry.text("says"), entry.strings("avoid")) == ("Animal.", ["creature"])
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
    size = entry.child("facts").child("size").text("says") or None
    return entry.text("says"), size, len(after.history.set_aside - before)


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


def test_a_third_rewrite_from_the_base_is_refused_whichever_is_kept(tmp_path):
    """Keeping any tip would drop a field nobody else wrote, so none is accepted (ogy-9x9wu)."""
    root = base(tmp_path)
    assert not merged(tmp_path, lambda r: edit(r, {"says": "One."}), size("Size."))
    branch(tmp_path, "ivy", "alice~1", merge="bob")
    branch(tmp_path, "jon", "main", write=size("J."))
    join(tmp_path, "ivy", "jon")
    assert outcomes(root, tmp_path) == []


@pytest.mark.parametrize("value", ["A.", "B."])
def test_a_settlement_merged_by_the_side_that_lost_and_wrote_on_keeps_only_the_later_write(tmp_path, value):
    root = base(tmp_path)
    assert merged(tmp_path, lambda r: edit(r, {"says": "A."}), lambda r: edit(r, {"says": "B."}))
    run_git_ours(tmp_path)
    assert keep(root, next(leaving(root, "A."))).can_save
    commit(tmp_path, "settled")
    run_git(tmp_path, "checkout", "-q", "bob", ambient=os.environ)
    size("Size.")(root)
    commit(tmp_path, "bob writes on")
    join(tmp_path, "bob", "alice")
    expected = {"A.": [], "B.": [("B.", "Size.", 2)]}  # keeping the settlement would drop bob's later size
    assert [item for item in outcomes(root, tmp_path) if item[0] == value] == expected[value]


def test_an_amount_and_a_unit_on_adjacent_lines_are_both_kept_or_neither_side_is(tmp_path):
    root = base(tmp_path)
    limit = "parameter/limit"
    create(root, {limit: {"area": "shop", "says": "Refund limit.", "value": 100, "unit": "usd"}})
    raise_it = {"id": "apply", "sets": {limit: {"value": 300}}}
    create(root, {"decision/refunds": {"area": "shop", "options": [raise_it, {"id": "omit"}]}})
    answer(root, "refunds")  # the entry's history starts with its first answer
    assert choose(root, "omit", decision="decision/refunds").can_save
    commit(tmp_path, "limit")
    assert merged(tmp_path, lambda r: edit(r, {"value": 200}, target=limit), lambda r: edit(r, {"unit": "eur"}, target=limit))
    run_git(tmp_path, "checkout", "-q", "--ours", "--", "entries", ambient=os.environ)
    commit(tmp_path, "ours")
    saved = contents(root)
    snapshot = load(root)
    seen = fork_seen(limit, snapshot.forks[limit])
    texts = []
    for key in snapshot.forks[limit]:
        result = resolve_fork(root, limit, key, seen, said="Keep it.", where="test", by="owner")
        assert not result.can_save
        texts.append(result.findings[0].text)
    assert contents(root) == saved
    assert sorted(text.split("nobody disputed: ")[1].split(" (edit")[0] for text in texts) == [
        'parameter/limit unit: from "usd" to "eur"',
        "parameter/limit value: from 100 to 200",
    ]


def test_the_same_field_with_another_beside_it_keeps_only_the_side_that_wrote_both(tmp_path):
    root = base(tmp_path)
    assert merged(tmp_path, lambda r: edit(r, {"says": "One.", "avoid": ["beast"]}), lambda r: edit(r, {"says": "Other."}))
    run_git_ours(tmp_path)
    saved = contents(root)
    only_says = next(leaving(root, "Other."))
    refused = keep(root, only_says)
    assert not refused.can_save
    assert 'term/animal avoid: from ["pet"] to ["beast"]' in refused.findings[0].text, refused.findings
    assert contents(root) == saved
    assert keep(root, next(leaving(root, "One."))).can_save
    assert load(root).entries[TARGET].strings("avoid") == ["beast"]


def test_the_resolve_command_lists_the_answer_it_set_aside_and_the_value_that_went_back(tmp_path, capsys):
    root = base(tmp_path)
    assert merged(tmp_path, other_card, other_value)
    run_git_ours(tmp_path)
    snapshot = load(root)
    seen = fork_seen(TARGET, snapshot.forks[TARGET])
    args = ["resolve", str(root), TARGET, "--keep", lines(root)["edit"], "--seen", seen, "--said", "Keep the edit.", "--by", "owner"]
    assert run(args) == 0, capsys.readouterr().out
    output = capsys.readouterr().out
    assert "set aside: the answer apply to decision/says" in output, output
    assert 'went back: term/animal says: from "Animal." to "A living one." is undone' in output, output
    assert "open again, the only answer was set aside: decision/says" in output
