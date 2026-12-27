"""One branch creates, removes, moves or renames an entry, or changes the answer that does; the other writes it: after a clean
Git merge the base opens, the clash is asked, and every choice settles it, also with a third branch and a later change of answer."""

from __future__ import annotations

import contextlib
import os
import random
from shutil import copytree

import any_yaml
import pytest
from git_porcelain import run_git
from tests.conftest import commit, init_repo
from tests.events import whole
from tests.events.settling import branch, clash, commit_all, paths, settle
from tests.events.test_v3_base_evidence import create

from ogy.adapters.cli import run
from ogy.effective.assignments import effective_answers
from ogy.effective.links import Finding
from ogy.entries.model import record_data
from ogy.entries.rules import Rule
from ogy.entries.values import is_missing
from ogy.events.history_writes import CARD
from ogy.storage.snapshot import load

PAIRS = list(whole.pairs())


def built(tmp_path, first, left, right, third):
    """A repository with the base on `main` and one branch per operation."""
    repo = tmp_path / "repo"
    repo.mkdir()
    init_repo(repo)
    (repo / "entries").mkdir()
    whole.base(repo / "entries")
    for operation in first:
        operation(repo / "entries")
    commit(repo, "base")
    for name, operation in (("a", left), ("b", right), ("c", third)):
        branch(repo, name, operation)
    return repo


def merged(repo, into: str, other: str) -> bool:
    """A clean Git merge; a conflict is undone and reported (an unfinished merge is not about whole entries)."""
    run_git(repo, "checkout", "-q", into, ambient=os.environ)
    try:
        run_git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "--no-edit", "-q", other, ambient=os.environ)
    except Exception:  # noqa: BLE001 - a Git text conflict
        run_git(repo, "merge", "--abort", ambient=os.environ)
        return False
    return True


def opened(repo, story, capsys):
    """The base loads, `check` is red exactly when something is asked or not written."""
    snapshot = load(repo / "entries")
    assert not snapshot.errors, f"{story}: does not open: {[error.text for error in snapshot.errors]}"
    code = run(["check", str(repo / "entries")])
    output = capsys.readouterr().out
    assert code == (1 if snapshot.forks else 0), f"{story}: check {code}: {output}"
    return snapshot


def resolved(repo, picks, story):
    """A complete set of offered options is accepted, leaves nothing open, and an entry is absent exactly where that was chosen."""
    root = repo / "entries"
    found = clash(root)
    result = settle(root, picks)
    assert result.can_save, f"{story}: {picks} refused: {[finding.text for finding in result.findings]}"
    after = load(root)
    assert not after.errors and not after.forks, f"{story}: {picks}: {[error.text for error in after.errors]} {dict(after.forks)}"
    assert run(["check", str(root)]) == 0, f"{story}: {picks}: check fails after settling"
    for choice in found.choices:
        if not choice.path and choice.id in picks and choice.target.startswith("term/"):
            removed = is_missing(dict(choice.options)[picks[choice.id]].value)
            assert (choice.target not in after.entries) == removed, f"{story}: {picks}: {choice.target} against the choice"
    cards = [answer.decision for answer in effective_answers(after)]
    assert len(cards) == len(set(cards)), f"{story}: {picks}: two answers to one card"
    commit_all(repo, "settled")


def reading(repo):
    """What is asked, as data, to compare two merge orders."""
    found = clash(repo / "entries")
    return sorted(
        (choice.target, choice.path, sorted((repr(option.value), sorted(option.events)) for _, option in choice.options))
        for choice in found.choices
        if choice.path != CARD or not choice.tied
    )


def every_retired_entry_is_readable(repo, story):
    """What was removed keeps its last text in the history."""
    snapshot = load(repo / "entries")
    for event in snapshot.history.events.values():
        for address, ref in event.child("before").data.items():
            if isinstance(ref, str):
                assert snapshot.history.resolve(address, ref, snapshot.entries), f"{story}: {address} at {ref} is unreadable"


@pytest.mark.parametrize("number", range(len(PAIRS)), ids=[f"{group}: {left} x {right}" for group, _, (left, _), (right, _) in PAIRS])
def test_a_clean_merge_of_changes_to_a_whole_entry_opens_and_settles(tmp_path, capsys, number):
    group, first, (left_name, left), (right_name, right) = PAIRS[number]
    rng = random.Random(number)  # noqa: S311 - a reproducible story, not a secret
    third_name, third = rng.choice(list(next(moves for name, _, moves in whole.GROUPS if name == group).items()))
    repo = built(tmp_path, first, left, right, third)
    story = f"{group}: {left_name} x {right_name}, then {third_name}"
    other = tmp_path / "other"
    copytree(repo, other)
    if not merged(repo, "a", "b"):
        pytest.skip("Git stops on the text")
    assert merged(other, "b", "a"), f"{story}: clean in one order only"
    opened(repo, story, capsys)
    opened(other, story, capsys)
    found = clash(repo / "entries")
    assert reading(repo) == reading(other), f"{story}: the other merge order asks another thing"
    offered = paths(found) if found.targets else []
    for index, picks in enumerate(rng.sample(offered, min(3, len(offered)))):
        copy = tmp_path / f"pick-{index}"
        copytree(repo, copy)
        resolved(copy, picks, story)
        every_retired_entry_is_readable(copy, story)
    if offered:
        picks = rng.choice(offered)
        story += f"; {picks}"
        resolved(repo, picks, story)
    if merged(repo, "a", "c"):
        opened(repo, f"{story}; the third branch", capsys)
        found = clash(repo / "entries")
        if found.targets:
            picks = rng.choice(paths(found))
            resolved(repo, picks, f"{story}; the third branch; {picks}")
    flips_still_load(repo, group, story, capsys)


def flips_still_load(repo, group, story, capsys):
    """An answer changed after the settlement: saved or refused in words, and the base stays sound."""
    decision = {"absent": "mk", "apart": "born", "created": "mk", "setter": "mk", "removable": "rm", "decision": "word"}[group]
    for option in ("a", "c", "a"):
        if f"decision/{decision}" not in load(repo / "entries").entries:
            return
        try:
            whole.flips(decision, option)(repo / "entries")
        except AssertionError:
            continue  # refused: the writer changed nothing
        opened(repo, f"{story}; flip {option}", capsys)


@pytest.mark.parametrize(("into", "other"), [("a", "b"), ("b", "a")])
def test_an_entry_renamed_on_one_side_and_edited_on_the_other_stands_once_with_the_edit(tmp_path, capsys, into, other):
    renamed, edited = whole.rename("term/noise", "din"), whole.patch("term/noise", {"avoid": ["roar"]})
    long = whole.patch("term/noise", {"says": "\n".join(f"Line {n} of a long description of the noise." for n in range(40))})
    repo = built(tmp_path, [whole.flips("keep", "a"), long], renamed, edited, edited)
    assert merged(repo, into, other)
    snapshot = opened(repo, "rename x patch", capsys)
    assert "term/noise" not in snapshot.entries
    assert snapshot.entries["term/din"].strings("avoid") == ["roar"]


def settled_every_way(tmp_path, repo, story):
    """Each set of offered options on its own copy, each settling to a base `check` accepts."""
    for index, picks in enumerate(paths(clash(repo / "entries"))):
        copy = tmp_path / f"{story}-{index}"
        copytree(repo, copy)
        resolved(copy, picks, f"{story}: {picks}")
        yield copy


def test_a_question_withdrawn_and_answered_apart_stays_open_to_a_branch_from_before(tmp_path, capsys):
    withdrawn = whole.withdraw("decision/mk", "decision/keep")
    repo = built(tmp_path, [whole.flips("keep", "a")], withdrawn, whole.flips("mk", "c", "a"), whole.flips("mk", "c"))
    assert merged(repo, "a", "b")
    for number, once in enumerate(settled_every_way(tmp_path, repo, "first")):
        if not merged(once, "a", "c"):
            continue
        opened(once, "the branch from before", capsys)
        if clash(once / "entries").targets:
            for copy in settled_every_way(tmp_path, once, f"second-{number}"):
                flips_still_load(copy, "setter", "withdrawn, settled twice", capsys)


def test_a_question_that_sets_a_renamed_entry_follows_the_rename(tmp_path, capsys):
    def asks_about_the_old_name(root) -> None:
        options = [{"id": "a"}, {"id": "c", "sets": {"term/noise": {"says": "Loud."}}}]
        fields = {"area": "shop", "says": "Louder?", "because": ["pain/lost"], "options": options}
        create(root, {"decision/louder": fields})

    renamed = whole.rename("term/noise", "din")
    repo = built(tmp_path, [whole.flips("keep", "a")], renamed, asks_about_the_old_name, renamed)
    assert merged(repo, "a", "b")
    opened(repo, "rename x a question about the old name", capsys)
    whole.flips("louder", "c")(repo / "entries")
    snapshot = opened(repo, "the option that names the old id, chosen", capsys)
    assert "term/noise" not in snapshot.entries and snapshot.entries["term/din"].text("says") == "Loud."
    whole.patch("decision/louder", {"says": "Louder still?"})(repo / "entries")
    opened(repo, "the citing question patched", capsys)


def test_an_entry_two_questions_create_stays_while_either_answer_creates_it(tmp_path, capsys):
    born, twin = whole.asked_anew("term/fresh", "born"), whole.asked_anew("term/fresh", "twin")
    repo = built(tmp_path, [], born, twin, born)
    assert merged(repo, "a", "b")
    if clash(repo / "entries").targets:
        repo = next(settled_every_way(tmp_path, repo, "twins"))
    chosen = {"born": "c", "twin": "c"}
    for name, option in zip(("born", "twin") * 2 + ("born",) * 2 + ("twin",) * 2, "aaccacac", strict=True):
        whole.flips(name, option)(repo / "entries")
        chosen[name] = option
        snapshot = opened(repo, f"{name}={option}", capsys)
        assert ("term/fresh" in snapshot.entries) == ("c" in chosen.values()), f"{name}={option}: {chosen}"


@pytest.mark.parametrize("apart", [True, False], ids=["withdrawn apart", "withdrawn after"])
def test_a_settlement_still_adds_up_after_the_rule_it_was_about_is_withdrawn(tmp_path, capsys, apart):
    moved, withdrawn = whole.move("term/cap"), whole.withdraw("term/cap", "decision/mk")
    repo = built(tmp_path, [whole.flips("mk", "c")], moved, moved, withdrawn)
    assert merged(repo, "a", "b")
    for number, once in enumerate(settled_every_way(tmp_path, repo, "moved")):
        if not apart:
            withdrawn(once / "entries")
        elif not merged(once, "a", "c"):
            continue
        opened(once, f"withdrawn, pick {number}", capsys)


def test_a_settlement_whose_result_would_not_open_is_refused_and_writes_nothing(tmp_path, capsys, monkeypatch):
    ours, theirs = whole.patch("term/noise", {"avoid": ["roar"]}), whole.patch("term/noise", {"avoid": ["din"]})
    repo = built(tmp_path, [], ours, theirs, ours)
    assert not merged(repo, "a", "b")
    with contextlib.suppress(Exception):
        run_git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "--no-edit", "-q", "b", ambient=os.environ)
    held = run_git(repo, "status", "--porcelain", "--untracked-files=all", ambient=os.environ)
    broken = Finding(variant=Rule.DUPLICATE_CREATION, subject="term/noise", text="would not hold", snapshot=load(repo / "entries").context)
    monkeypatch.setattr("ogy.write.publication.check", lambda _: [broken])
    result = settle(repo / "entries", {"1": "a"})
    assert not result.can_save
    assert "would not open (term/noise: would not hold); nothing was changed" in result.findings[0].text, result.findings
    assert run_git(repo, "status", "--porcelain", "--untracked-files=all", ambient=os.environ) == held


def as_blocks(operation):
    """The write as the earlier code made it: the retained content as block YAML, which Git then leaves unmerged."""

    def done(root) -> None:
        operation(root)
        for path in (root / "history" / "content").glob("*.yml"):
            any_yaml.replace(path, any_yaml.load_plain(path.read_text()))

    return done


ROAR = whole.patch("term/noise", {"avoid": ["roar"]})
HELD = {
    "withdrawn x edited": (whole.withdraw("term/noise", "decision/keep"), ROAR),
    "edited x edited, markers": (ROAR, whole.patch("term/noise", {"avoid": ["din"]})),
    "content written two ways": (ROAR, as_blocks(ROAR)),
}


@pytest.mark.parametrize("story", HELD)
def test_a_clash_git_holds_open_settles_the_same_with_the_cache_off_and_filled(tmp_path, monkeypatch, story):
    """Given a stopped merge, the question asked and what settling it leaves do not depend on the cache."""
    repo = built(tmp_path, [whole.flips("keep", "a")], *HELD[story], ROAR)
    assert not merged(repo, "a", "b")
    with contextlib.suppress(Exception):
        run_git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "--no-edit", "-q", "b", ambient=os.environ)
    assert run_git(repo, "diff", "--name-only", "--diff-filter=U", ambient=os.environ).split()
    monkeypatch.setenv("OGY_CACHE_HOME", str(tmp_path / "cache"))
    copies = {mode: copytree(repo, tmp_path / mode) for mode in ("off", "on")}
    seen = {}
    for mode, copy in copies.items():
        monkeypatch.setenv("OGY_CACHE", mode)
        root = copy / "entries"
        load(root)  # fills the cache of the copy that has one
        unmerged = run_git(copy, "diff", "--name-only", "--diff-filter=U", ambient=os.environ).split()
        if all("/history/content/" in name for name in unmerged):
            run_git(copy, "checkout", "-q", "--ours", "--", *unmerged, ambient=os.environ)
            run_git(copy, "add", *unmerged, ambient=os.environ)
        found = clash(root)
        picks = paths(found)[0]
        result = settle(root, picks)
        assert result.can_save, (mode, result.findings)
        after = load(root)
        assert not after.errors and not after.forks, (mode, after.errors)
        seen[mode] = (
            found.fingerprint,
            picks,
            {address: record_data(entry) for address, entry in after.entries.items()},
            sorted((answer.decision, answer.option.text("id")) for answer in effective_answers(after)),
        )
    assert seen["on"] == seen["off"]
