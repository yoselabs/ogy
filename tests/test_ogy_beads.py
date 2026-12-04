"""The tracker runner (tools/ogy_beads.py, decision software/cli/decision/work-to-tracker): it plans create, rewrite and close from
`ogy work --tracker` and the tasks the tracker holds, keyed by the external ref (decision product/inspection/decision/task-identity),
never touches a task that has neither the label nor a key, and writes only with --apply from main's tip. The round trips run on a
real bd database in a temporary folder, through shelf's any-tracker."""

import os
import shutil
from dataclasses import replace
lazy from pathlib import Path

import pytest
from any_tracker import Close, Held, Item, Rewrite, Warn
from any_tracker.plan import key_of as step_key
from beads_client import Bd, NewBead
from beads_client.runner import subprocess_runner
from git_porcelain import RealRepo
from tests.conftest import SOURCE, commit
from tools import ogy_beads
from tools.ogy_beads import (
    LEGACY_ADDRESS,
    LEGACY_DECIDED,
    LEGACY_DECISION,
    LEGACY_FINGERPRINT,
    LEGACY_OPTION,
    LEGACY_WORK,
    adopt,
    find,
    key_of,
    main,
    plan,
    refusal,
)

A, B, C = "product/app/rule/a", "product/app/rule/b", "product/app/rule/c"
D1, D2 = "software/ontology/decision/one", "software/ontology/decision/two"
KB = "kb"  # the label of the fixtures' enum


def _item(key: str, title: str = "t", body: str = "b", *, owed: bool = True) -> Item:
    return Item(key, f"{title} {key}", body, (KB,), owed)


def _held(id_: str, item: Item, **fields: object) -> Held:
    return Held(id_, item.key, item.fingerprint, **fields)  # type: ignore[arg-type]


def _steps(items: list[Item], held: list[Held]) -> list[tuple[str, str]]:
    return [(type(step).__name__.lower(), step_key(step)) for step in plan(items, held).steps]


@pytest.mark.parametrize(
    ("items", "held", "wanted"),
    [
        ([_item(A)], [], [("create", A)]),  # a work item no task holds
        ([_item(A, "new")], [_held("t-1", _item(A))], [("rewrite", A)]),  # its title or body changed
        ([_item(A)], [_held("t-1", _item(A))], []),  # current: nothing to do
        ([], [_held("t-1", _item(A))], [("close", A)]),  # built or removed: the work left no longer lists it
        ([_item(A), _item(C)], [_held("t-2", _item(B))], [("create", A), ("close", B), ("create", C)]),
        # a task named by a decision is never created by the sync, and never closed for being absent from the work list
        ([_item(f"decision:{D1}")], [], []),
        ([], [_held("t-1", _item(f"decision:{D1}"))], []),
        ([_item(f"decision:{D1}", "now")], [_held("t-1", _item(f"decision:{D1}"))], [("rewrite", f"decision:{D1}")]),
        ([_item(f"decision:{D1}", owed=False)], [_held("t-1", _item(f"decision:{D1}"))], [("close", f"decision:{D1}")]),
        # a key held twice is a warning, never a guess; a task with the label and no key is one too
        ([_item(A)], [_held("t-1", _item(A)), _held("t-2", _item(A))], [("warn", A)]),
        ([_item(A)], [_held("t-1", _item(A)), Held("t-3", "", "x")], [("warn", "")]),
    ],
    ids=[
        "create",
        "rewrite",
        "current",
        "close",
        "mixed",
        "decision-not-created",
        "decision-not-closed",
        "decision-rewritten",
        "decision-cited",
        "duplicate",
        "unkeyed",
    ],
)
def test_the_plan_makes_the_tasks_match_the_work_left(items: list[Item], held: list[Held], wanted: list[tuple[str, str]]) -> None:
    assert _steps(items, held) == wanted  # in key order, work items before decision tasks


def test_a_closed_task_whose_work_is_owed_is_a_warning_not_a_new_task() -> None:
    steps = plan([_item(A)], [_held("t-1", _item(A), closed=True, close_reason="hand")]).steps
    assert [type(step) for step in steps] == [Warn]  # nothing is set back to work, and no second task is made


# ---- a real bd database in a temporary folder -----------------------------------------------------------------------------------------


@pytest.fixture
def bd(tmp_path: Path) -> Bd:
    if shutil.which("bd") is None:
        pytest.fail("bd is not installed: the round trips need a real database (run `mise install`)")
    home = tmp_path / "tracker"
    home.mkdir()
    started = subprocess_runner(["bd", "init", "--quiet", "--prefix", "t"], str(home))
    assert started.code == 0, started.err
    return Bd("test", cwd=str(home), env=os.environ)


def _old(bd: Bd, key: str, *, legacy: str = LEGACY_WORK, title: str = "old title", body: str = "old body") -> str:
    """A task as the old runner made it: a label of its own and the key in metadata."""
    made = bd.create(NewBead(title, description=body, labels=(legacy,)))
    meta = {LEGACY_ADDRESS: key, LEGACY_FINGERPRINT: "f"} if legacy == LEGACY_WORK else {LEGACY_DECIDED: key, LEGACY_OPTION: "a"}
    bd.update(made, metadata=meta)
    return made


def _item_of(bd: Bd, id_: str) -> Item:
    bead = bd.show(id_)
    assert bead is not None
    return Item(bead.external_ref, bead.title, bead.description, bead.labels)


def test_adoption_keeps_every_open_task_under_its_external_ref(bd: Bd) -> None:
    """The migration: no open task is closed and made again; each keeps its id, its claim and its comments, and the plan before
    the adoption is the plan after it."""
    mine, claimed, decided = _old(bd, A), _old(bd, B), _old(bd, D1, legacy=LEGACY_DECISION)
    assert bd.claim(claimed)
    bd.comment(mine, "a person wrote here")
    hand = bd.create(NewBead("by hand", description="no label"))
    gone = _old(bd, "product/app/rule/closed")
    bd.close(gone, "done long ago")
    wanted = [
        Item(A, "old title", "old body", (KB,)),
        Item(B, "old title", "old body", (KB,)),
        Item(C, "new", "work", (KB,)),
        Item(f"decision:{D1}", "old title", "old body", (KB,), owed=False),
    ]
    adoptions, refused = find(bd)
    assert not refused and {one.id for one in adoptions} == {mine, claimed, decided}  # open tasks only; hand and closed ones are not
    steps = ogy_beads.plan_now(bd, ogy_beads.BeadsTracker(bd), KB, wanted, adoptions).writes
    before = [(type(s).__name__, step_key(s)) for s in steps]
    assert before == [("Create", C), ("Close", f"decision:{D1}")]  # only the new item and the cited decision; nothing about A or B
    assert ogy_beads.write(bd, ogy_beads.BeadsTracker(bd), KB, wanted, adoptions) == []
    assert (bd.show(mine) or pytest.fail()).external_ref == A and (bd.show(claimed) or pytest.fail()).assignee
    task = bd.show(mine)
    assert task is not None and task.labels == (KB,) and not task.metadata and task.comment_count == 1  # old key, old label gone
    assert (bd.show(decided) or pytest.fail()).status == "closed"  # the cited decision's task closed under its new key
    assert (bd.show(hand) or pytest.fail()).labels == () and (bd.show(hand) or pytest.fail()).status == "open"  # never touched
    assert (bd.show(gone) or pytest.fail()).labels == (LEGACY_WORK,)  # a closed bead is not adopted
    after = ogy_beads.plan_now(bd, ogy_beads.BeadsTracker(bd), KB, wanted, find(bd)[0])
    assert not after.writes and not after.warnings  # a fixed point


def test_adoption_runs_again_after_it_stopped_halfway(bd: Bd) -> None:
    """Its last write takes the old label off, so a task whose external ref and label are written but not the rest is found again
    and its key is read from the external ref."""
    stopped = _old(bd, A)
    bd.call("update", stopped, "--external-ref", A)
    bd.add_label(stopped, KB)
    bd.update(stopped, unset_metadata=[LEGACY_ADDRESS, LEGACY_FINGERPRINT])
    adoptions, refused = find(bd)
    assert not refused and [(one.id, one.key) for one in adoptions] == [(stopped, A)]
    adopt(bd, adoptions, KB)
    adopt(bd, adoptions, KB)  # and again: nothing left to write
    task = bd.show(stopped)
    assert task is not None and task.labels == (KB,) and task.external_ref == A
    assert find(bd) == ([], [])


def test_a_task_that_cannot_be_keyed_is_reported_and_left_alone(bd: Bd) -> None:
    lost = bd.create(NewBead("created, metadata write failed", description="d", labels=(LEGACY_WORK,)))
    other = _old(bd, A)
    bd.call("update", other, "--external-ref", "gh-9")
    adoptions, refused = find(bd)
    assert adoptions == [] and len(refused) == 2
    assert lost in refused[0] + refused[1] and "gh-9" in " ".join(refused) and other in " ".join(refused)
    assert (bd.show(lost) or pytest.fail()).labels == (LEGACY_WORK,)  # nothing written for either


def test_the_key_comes_from_the_old_metadata_or_the_external_ref(bd: Bd) -> None:
    work, decided = _old(bd, A), _old(bd, D1, legacy=LEGACY_DECISION)
    assert key_of(bd.show(work) or pytest.fail(), LEGACY_WORK) == A
    assert key_of(bd.show(decided) or pytest.fail(), LEGACY_DECISION) == f"decision:{D1}"


def test_a_key_another_task_holds_is_refused_and_reported(bd: Bd) -> None:
    """Fenced creates: bd keeps no external ref unique, the adapter looks first and reports `key_held`; the rest of the plan goes on."""
    hand = bd.create(NewBead("by hand", description="holds the key", external_ref=A))
    wanted = [_item(A), _item(B)]
    problems = ogy_beads.write(bd, ogy_beads.BeadsTracker(bd), KB, wanted, [])
    assert len(problems) == 1 and "key_held" in problems[0] and hand in problems[0] and A in problems[0]
    assert {bead.external_ref for bead in bd.find(label=KB)} == {B}  # B was still written


def test_a_stale_write_is_reported_and_stops_the_run(bd: Bd, monkeypatch: pytest.MonkeyPatch) -> None:
    mine = _old(bd, A)
    adoptions, _ = find(bd)
    adopt(bd, adoptions, KB)
    tracker = ogy_beads.BeadsTracker(bd)
    read = ogy_beads.held_now(tracker, KB, [])
    monkeypatch.setattr(ogy_beads, "held_now", lambda *_: read)
    assert bd.claim(mine)  # someone takes the task after it was read
    problems = ogy_beads.write(bd, tracker, KB, [_item(A, "changed")], [])
    assert len(problems) == 1 and "stale" in problems[0] and mine in problems[0]
    assert (bd.show(mine) or pytest.fail()).title == "old title"  # the stale write wrote nothing


# ---- the command -----------------------------------------------------------------------------------------------------------------


def git(repo: Path, *args: str) -> str:
    return RealRepo(repo, ambient=os.environ).run(repo, *args).out


def _tracked(repo: Path) -> Path:
    (repo / "docs/kb/product/app/rule").mkdir(parents=True)
    (repo / "docs/kb/product/app/rule/a.yml").write_text(f"says: It holds.\nsrc: ['{SOURCE}']\n")
    (repo / "docs/kb/product/inspection").mkdir(parents=True)
    (repo / "docs/kb/product/inspection/area.yml").write_text("says: What the tracker holds.\n")
    (repo / "docs/kb/product/inspection/enums.yml").write_text(
        "- id: task-label\n  says: The label of the sync's tasks.\n  members: [kb]\n"
    )
    commit(repo, "a rule and the label")
    return repo


def _keys(bd: Bd) -> set[str]:
    return {bead.external_ref for bead in bd.find(label=KB)}


def test_main_shows_the_plan_and_writes_only_with_apply(repo: Path, bd: Bd, capsys: pytest.CaptureFixture[str]) -> None:
    _tracked(repo)
    assert main(["--repo", str(repo)], bd) == 0
    shown = capsys.readouterr().out
    assert f"create - {A}" in shown and "to create" in shown
    assert bd.find(include_closed=True) == []  # show only: nothing written
    assert main(["--repo", str(repo), "--apply"], bd) == 0
    assert A in _keys(bd) and all(KB in bead.labels for bead in bd.find(label=KB))
    capsys.readouterr()
    assert main(["--repo", str(repo)], bd) == 0  # a fixed point: nothing more to do
    assert "0 to create, 0 to rewrite, 0 to reopen, 0 to close" in capsys.readouterr().out


def test_main_fails_without_a_label_in_the_knowledge_base(repo: Path, bd: Bd, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--repo", str(repo)], bd) == 1  # the fixture's knowledge base has no task-label enum
    assert "names no task label" in capsys.readouterr().err


def test_main_leaves_a_task_that_has_neither_the_label_nor_a_key(repo: Path, bd: Bd) -> None:
    hand = bd.create(NewBead("an idea of my own", description="by hand"))
    _tracked(repo)
    assert main(["--repo", str(repo), "--apply"], bd) == 0
    assert (bd.show(hand) or pytest.fail()).status == "open"


def test_main_fails_on_a_warning_after_writing_the_rest(repo: Path, bd: Bd, capsys: pytest.CaptureFixture[str]) -> None:
    _tracked(repo)
    shut = bd.create(NewBead("closed by hand", description="d", labels=(KB,), external_ref=A))
    bd.close(shut, "by hand")  # its work is still owed
    assert main(["--repo", str(repo), "--apply"], bd) == 1
    assert "closed_owed" in capsys.readouterr().err and (bd.show(shut) or pytest.fail()).status == "closed"


def test_apply_writes_on_main_tip(repo: Path, bd: Bd) -> None:
    """Decision product/inspection/decision/tracker-written-from (main-tip): HEAD is main's tip, so --apply writes."""
    assert main(["--repo", str(_tracked(repo)), "--apply"], bd) == 0
    assert A in _keys(bd)


def _seed_legacy(bd: Bd) -> str:
    """A task the old runner made, and one it could not key: a refused apply must adopt neither and still say so."""
    bd.create(NewBead("created, metadata write failed", description="d", labels=(LEGACY_WORK,)))
    return _old(bd, A)


def assert_untouched(bd: Bd, legacy: str, before: int) -> None:
    task = bd.show(legacy)
    assert task is not None and task.labels == (LEGACY_WORK,) and task.external_ref == "" and task.metadata[LEGACY_ADDRESS] == A
    assert [bead.title for bead in bd.find(include_closed=True)].count("old title") == 1  # and nothing was created
    assert len(bd.find(include_closed=True)) == before  # not one bead more or fewer


@pytest.mark.parametrize("rev", ["HEAD", "main"])
def test_apply_refuses_when_head_is_not_main_tip(repo: Path, bd: Bd, rev: str, capsys: pytest.CaptureFixture[str]) -> None:
    """Decision product/inspection/decision/tracker-written-from: another HEAD prints the plan, writes nothing, exits 1;
    a --rev naming main's tip does not get around it."""
    _tracked(repo)
    legacy = _seed_legacy(bd)
    before = len(bd.find(include_closed=True))
    git(repo, "checkout", "-q", "-b", "feature")
    (repo / "later.txt").write_text("x")
    commit(repo, "ahead of main")
    assert main(["--repo", str(repo), "--rev", rev, "--apply"], bd) == 1
    out = capsys.readouterr()
    assert "to create" in out.out and "not the tip of main" in out.err and "just tasks --apply" in out.err
    assert "adopt " in out.out and "holds no key" in out.err  # the plan and the problems are shown before the refusal
    assert_untouched(bd, legacy, before)


def test_apply_refuses_a_rev_that_is_not_main_tip_even_on_main(repo: Path, bd: Bd) -> None:
    older = git(repo, "rev-parse", "HEAD").strip()
    _tracked(repo)
    assert "not the tip of main" in refusal(repo, older)
    legacy = _seed_legacy(bd)
    before = len(bd.find(include_closed=True))
    assert main(["--repo", str(repo), "--rev", older, "--apply"], bd) == 1
    assert_untouched(bd, legacy, before)


def test_a_plan_is_shown_on_any_commit(repo: Path, bd: Bd) -> None:
    _tracked(repo)
    git(repo, "checkout", "-q", "-b", "feature")
    (repo / "later.txt").write_text("x")
    commit(repo, "ahead of main")
    assert main(["--repo", str(repo)], bd) == 0


def test_the_runner_answers_help_and_refuses_an_unknown_flag(capsys: pytest.CaptureFixture[str]) -> None:
    """ADR 0025: `tools/ogy_beads.py --help` prints its usage and changes nothing; an unknown flag exits 2."""
    with pytest.raises(SystemExit) as helped:
        main(["--help"])
    assert helped.value.code == 0 and "--apply" in capsys.readouterr().out
    with pytest.raises(SystemExit) as refused:
        main(["--no-such-flag"])
    assert refused.value.code == 2


def test_the_plan_is_the_same_for_a_removed_item_with_no_body() -> None:
    """A removal item has a title and no text of its own; the plan makes and keeps it like any other."""
    assert _steps([Item(A, "removed: " + A, "", (KB,))], []) == [("create", A)]
    assert [type(step) for step in plan([], [_held("t-1", _item(A))]).steps] == [Close]
    assert [type(step) for step in plan([_item(A, "new")], [_held("t-1", _item(A))]).steps] == [Rewrite]


def test_a_decisions_task_keeps_the_body_its_session_wrote(bd: Bd) -> None:
    """Task bodies are decision task-body's: the sync follows only the title of a decision's task."""
    written = bd.create(
        NewBead(
            "Build one: a",
            description="2026-12-01: written by the session, with its explanation",
            labels=(KB,),
            external_ref=f"decision:{D1}",
        )
    )
    tracker = ogy_beads.BeadsTracker(bd)
    same = Item(f"decision:{D1}", "Build one: a", "rule-printed text", (KB,))
    assert ogy_beads.plan_now(bd, tracker, KB, [same], []).steps == ()  # the body differs and is left alone
    again = replace(same, title="Build one: b")
    assert ogy_beads.write(bd, tracker, KB, [again], []) == []
    task = bd.show(written)
    assert task is not None and task.title == "Build one: b" and task.description.startswith("2026-12-01")


def test_a_decisions_task_without_the_label_is_reported(bd: Bd, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    hand = bd.create(NewBead("Build one: a", description="opened by a session", external_ref=f"decision:{D1}"))
    labelled = bd.create(NewBead("Build two: a", description="ok", labels=(KB,), external_ref=f"decision:{D2}"))
    assert ogy_beads.unlabelled_decisions(bd, KB) and hand in ogy_beads.unlabelled_decisions(bd, KB)[0]
    assert len(ogy_beads.unlabelled_decisions(bd, KB)) == 1 and labelled not in ogy_beads.unlabelled_decisions(bd, KB)[0]
    _tracked(repo)
    assert main(["--repo", str(repo)], bd) == 1
    assert hand in capsys.readouterr().err


def test_a_bd_that_lints_what_it_is_given_reaches_a_fixed_point(repo: Path, bd: Bd, capsys: pytest.CaptureFixture[str]) -> None:
    """The real database refuses a task without a description or acceptance section: adopt and apply on such a database, and the
    next dry run plans nothing (the adapter's own section and the body read back never make an endless rewrite)."""
    _old(bd, A)
    bd.create(NewBead("by hand", description="no label"))
    for key, value in (("validation.on-create", "error"), ("validation.on-close", "error"), ("create.require-description", "true")):
        done = subprocess_runner(["bd", "config", "set", key, value], bd.cwd)
        assert done.code == 0, done.err
    _tracked(repo)
    assert main(["--repo", str(repo), "--apply"], bd) == 0, capsys.readouterr().err
    capsys.readouterr()
    assert main(["--repo", str(repo)], bd) == 0
    assert "0 to adopt, 0 to create, 0 to rewrite, 0 to reopen, 0 to close" in capsys.readouterr().out
