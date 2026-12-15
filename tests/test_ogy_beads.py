"""The tracker runner (tools/ogy_beads.py, decision software/cli/decision/work-to-tracker): it plans create, rewrite and close from
`ogy work --tracker` and the tasks the tracker holds, keyed by the external ref (decision product/inspection/decision/task-identity),
never touches a task that has neither the label nor a key, and writes only with --apply from main's tip. The round trips run on a
real bd database in a temporary folder, through shelf's any-tracker."""

import argparse
import ast
import os
import shutil
from dataclasses import replace
lazy from pathlib import Path

import pytest
from any_tracker import Close, Held, Item, Reopen, Rewrite, Warn
from any_tracker.plan import key_of as step_key
from beads_client import Bd, NewBead
from beads_client.runner import subprocess_runner
from git_porcelain import RealRepo
from tests.conftest import commit, isolate_git
from tests.v1_fixtures import SOURCE
from tools import ogy_beads
from tools.ogy_beads import main, plan, refusal

from ogy.tracker import SESSION_MARK
from ogy.v3 import cli as v3_cli

A, B, C = "product/app/rule/a", "product/app/rule/b", "product/app/rule/c"
D1, D2 = "software/ontology/decision/one", "software/ontology/decision/two"
KB = "kb"  # the label of the fixtures' enum
ACCEPT = "Done when the work is gone."


def _item(key: str, title: str = "t", body: str = "b", *, owed: bool = True) -> Item:
    return Item(key, f"{title} {key}", body, (KB,), owed, ACCEPT)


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


@pytest.fixture(autouse=True)
def _own_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """A git hook exports GIT_DIR (and friends); a child `bd init` then acts on the real repository: it commits there and fails the run.
    Every test here builds its own repository or database, so none may inherit the caller's."""
    for name in HOOK_ENV:
        monkeypatch.delenv(name, raising=False)


HOOK_ENV = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_PREFIX", "BEADS_DIR")


@pytest.fixture(scope="session")
def bd_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """One `bd init` per worker: the empty database every test copies (a copy is a few milliseconds; an init is seconds of bd and git)."""
    if shutil.which("bd") is None:
        pytest.fail("bd is not installed: the round trips need a real database (run `mise install`)")
    home = tmp_path_factory.mktemp("bd-template")
    with pytest.MonkeyPatch.context() as sandbox:  # the same Git sandbox every test runs in (tests/conftest.py)
        isolate_git(sandbox, home.parent)
        for name in HOOK_ENV:
            sandbox.delenv(name, raising=False)
        started = subprocess_runner(["bd", "init", "--quiet", "--prefix", "t"], str(home), env=dict(os.environ))
    assert started.code == 0, started.err
    return home


@pytest.fixture
def bd(tmp_path: Path, bd_template: Path) -> Bd:
    home = tmp_path / "tracker"
    shutil.copytree(bd_template, home, symlinks=True)
    return Bd("test", cwd=str(home), env=os.environ)


def _task(bd: Bd, key: str, *, title: str = "old title", body: str = "old body") -> str:
    """An ordinary task of the sync: its label and its key, text that differs from what the work wants."""
    return bd.create(NewBead(title, description=body, labels=(KB,), external_ref=key))


def _item_of(bd: Bd, id_: str) -> Item:
    bead = bd.show(id_)
    assert bead is not None
    return Item(bead.external_ref, bead.title, bead.description, bead.labels, acceptance=ACCEPT)


def test_a_key_another_task_holds_is_refused_and_reported(bd: Bd) -> None:
    """Fenced creates: bd keeps no external ref unique, the adapter looks first and reports `key_held`; the rest of the plan goes on."""
    hand = bd.create(NewBead("by hand", description="holds the key", external_ref=A))
    wanted = [_item(A), _item(B)]
    problems = ogy_beads.write(bd, ogy_beads.BeadsTracker(bd), KB, wanted)
    assert len(problems) == 1 and "key_held" in problems[0] and hand in problems[0] and A in problems[0]
    assert {bead.external_ref for bead in bd.find(label=KB)} == {B}  # B was still written


def test_a_stale_write_is_reported_and_stops_the_run(bd: Bd, monkeypatch: pytest.MonkeyPatch) -> None:
    mine = _task(bd, A)
    tracker = ogy_beads.BeadsTracker(bd)
    read = ogy_beads.held_now(tracker, KB)
    monkeypatch.setattr(ogy_beads, "held_now", lambda *_: read)
    assert bd.claim(mine)  # someone takes the task after it was read
    problems = ogy_beads.write(bd, tracker, KB, [_item(A, "changed")])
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
    assert "0 to create, 0 to rewrite, 0 to close, 0 errors" in capsys.readouterr().out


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
    out = capsys.readouterr()
    assert f"error {shut} {A} closed_owed" in out.out and "still owed" in out.out  # the error is in the log, naming task and key
    assert (bd.show(shut) or pytest.fail()).status == "closed"  # not set back
    assert len(bd.find(include_closed=True, external_ref=A)) == 1  # and not made again


def test_apply_writes_on_main_tip(repo: Path, bd: Bd) -> None:
    """Decision product/inspection/decision/tracker-written-from (main-tip): HEAD is main's tip, so --apply writes."""
    assert main(["--repo", str(_tracked(repo)), "--apply"], bd) == 0
    assert A in _keys(bd)


def _seed(bd: Bd) -> str:
    """A task that would be rewritten and a decision's task without the label (an error): a refused apply writes neither, says both."""
    bd.create(NewBead("no label", description="d", external_ref=f"decision:{D1}"))
    return _task(bd, A)


def assert_untouched(bd: Bd, task_id: str, before: int) -> None:
    task = bd.show(task_id)
    assert task is not None and task.title == "old title" and task.description == "old body" and task.external_ref == A
    assert [bead.title for bead in bd.find(include_closed=True)].count("old title") == 1  # and nothing was created
    assert len(bd.find(include_closed=True)) == before  # not one bead more or fewer


@pytest.mark.parametrize("rev", ["HEAD", "main"])
def test_apply_refuses_when_head_is_not_main_tip(repo: Path, bd: Bd, rev: str, capsys: pytest.CaptureFixture[str]) -> None:
    """Decision product/inspection/decision/tracker-written-from: another HEAD prints the plan, writes nothing, exits 1;
    a --rev naming main's tip does not get around it."""
    _tracked(repo)
    seeded = _seed(bd)
    before = len(bd.find(include_closed=True))
    git(repo, "checkout", "-q", "-b", "feature")
    (repo / "later.txt").write_text("x")
    commit(repo, "ahead of main")
    assert main(["--repo", str(repo), "--rev", rev, "--apply"], bd) == 1
    out = capsys.readouterr()
    assert "to create" in out.out and "not the tip of main" in out.err and "just tasks --apply" in out.err
    assert "to rewrite" in out.out and "carries no label" in out.out  # the plan and the errors are shown before the refusal
    assert_untouched(bd, seeded, before)


def test_apply_refuses_a_rev_that_is_not_main_tip_even_on_main(repo: Path, bd: Bd) -> None:
    older = git(repo, "rev-parse", "HEAD").strip()
    _tracked(repo)
    assert "not the tip of main" in refusal(repo, older)
    seeded = _seed(bd)
    before = len(bd.find(include_closed=True))
    assert main(["--repo", str(repo), "--rev", older, "--apply"], bd) == 1
    assert_untouched(bd, seeded, before)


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


@pytest.mark.parametrize("args", [["--appl"], ["--tra", "tracker"]])
def test_tracker_parser_refuses_abbreviated_flags(args: list[str]) -> None:
    """ogy-fi13: Given a flag prefix, parsing refuses it before any tracker access."""
    with pytest.raises(SystemExit) as refused:
        ogy_beads.parser().parse_args(args)
    assert refused.value.code == 2


def test_tracker_parser_accepts_exact_apply_and_help_without_tracker(capsys: pytest.CaptureFixture[str]) -> None:
    parser = ogy_beads.parser()
    assert parser.parse_args(["--apply"]).apply is True
    assert parser.parse_args([]).apply is False
    with pytest.raises(SystemExit) as helped:
        parser.parse_args(["--help"])
    assert helped.value.code == 0
    assert "usage: ogy-tasks" in capsys.readouterr().out


def _abbreviating_parsers(source: str) -> list[int]:
    tree = ast.parse(source)
    names = {"ArgumentParser", "add_parser"}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "argparse":
            names.update(alias.asname or alias.name for alias in node.names if alias.name == "ArgumentParser")
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Attribute) and node.value.attr in names:
            names.update(target.id for target in node.targets if isinstance(target, ast.Name))
    return [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and (
            (isinstance(node.func, ast.Attribute) and node.func.attr in names)
            or (isinstance(node.func, ast.Name) and node.func.id in names)
        )
        and not any(
            keyword.arg == "allow_abbrev" and isinstance(keyword.value, ast.Constant) and keyword.value.value is False
            for keyword in node.keywords
        )
    ]


def test_all_parser_constructors_disable_abbreviations() -> None:
    """ogy-fi13: Every root and subparser in the command trees requires exact flags."""
    root = Path(__file__).resolve().parents[1]
    violations = [
        f"{path.relative_to(root)}:{line}"
        for directory in ("src", "tools", "scripts")
        for path in (root / directory).rglob("*.py")
        for line in _abbreviating_parsers(path.read_text())
    ]
    assert not violations, violations


def test_shared_parser_helpers_disable_abbreviations() -> None:
    pending = [ogy_beads.parser(), ogy_beads.cli.parser(), v3_cli.parser()]
    while pending:
        parser = pending.pop()
        assert parser.allow_abbrev is False, parser.prog
        for action in parser._actions:
            if isinstance(action.choices, dict):
                pending.extend(child for child in action.choices.values() if isinstance(child, argparse.ArgumentParser))


@pytest.mark.parametrize(
    "source",
    [
        "argparse.ArgumentParser()",
        "ArgumentParser(allow_abbrev=True)",
        "commands.add_parser('write')",
        "from argparse import ArgumentParser as Parser\nParser()",
        "add = root.add_subparsers().add_parser\nadd('write')",
    ],
)
def test_parser_guard_detects_missing_or_enabled_abbreviations(source: str) -> None:
    assert _abbreviating_parsers(source)


def test_the_plan_is_the_same_for_a_removed_item_with_no_body() -> None:
    """A removal item has a title and no text of its own; the plan makes and keeps it like any other."""
    assert _steps([Item(A, "removed: " + A, "", (KB,), acceptance=ACCEPT)], []) == [("create", A)]
    assert [type(step) for step in plan([], [_held("t-1", _item(A))]).steps] == [Close]
    assert [type(step) for step in plan([_item(A, "new")], [_held("t-1", _item(A))]).steps] == [Rewrite]


def test_a_decisions_task_gets_the_head_and_keeps_the_text_its_session_wrote(bd: Bd) -> None:
    """Decision task-body: the head is printed by rule, what the session wrote follows the mark and is never destroyed, and the
    result is stable (a second sync plans nothing, whatever the session text holds)."""
    written = bd.create(
        NewBead(
            "Build one: a",
            description="2026-12-01: written by the session, with its explanation",
            labels=(KB,),
            external_ref=f"decision:{D1}",
        )
    )
    tracker = ogy_beads.BeadsTracker(bd)
    head = Item(f"decision:{D1}", "Build one: a", f"What it achieves:\n  one\n\n{SESSION_MARK}", (KB,), acceptance=ACCEPT)
    assert [type(s) for s in ogy_beads.plan_now(bd, tracker, KB, [head]).steps] == [Rewrite]  # the head is new
    assert ogy_beads.write(bd, tracker, KB, [head]) == []
    task = bd.show(written)
    assert task is not None and task.description.startswith("What it achieves:")
    assert task.description.endswith("2026-12-01: written by the session, with its explanation")
    assert task.description.count(SESSION_MARK) == 1
    assert ogy_beads.plan_now(bd, tracker, KB, [head]).steps == ()  # stable
    again = replace(head, title="Build one: b", body=head.body.replace("one", "two"))
    assert ogy_beads.write(bd, tracker, KB, [again]) == []
    task = bd.show(written)
    assert task is not None and task.title == "Build one: b" and "two" in task.description
    assert task.description.endswith("2026-12-01: written by the session, with its explanation")  # kept through the second rewrite
    assert ogy_beads.plan_now(bd, tracker, KB, [again]).steps == ()
    done = replace(again, owed=False)  # cited: it closes, its text refreshed, the session text still there
    assert ogy_beads.write(bd, tracker, KB, [done]) == []
    assert (bd.show(written) or pytest.fail()).status == "closed"


def test_a_decisions_task_with_no_session_text_is_stable(bd: Bd) -> None:
    made = bd.create(NewBead("Build one: a", description="(no description)", labels=(KB,), external_ref=f"decision:{D1}"))
    tracker = ogy_beads.BeadsTracker(bd)
    head = Item(f"decision:{D1}", "Build one: a", f"head\n\n{SESSION_MARK}", (KB,), acceptance=ACCEPT)
    assert ogy_beads.write(bd, tracker, KB, [head]) == []
    assert (bd.show(made) or pytest.fail()).description.strip() == head.body
    assert ogy_beads.plan_now(bd, tracker, KB, [head]).steps == ()


def test_a_closed_task_with_owed_work_is_an_error_even_when_the_sync_closed_it() -> None:
    """Decision task-and-work-disagree (close-refreshed-owed-is-error): nothing is set back to work; the error names what is owed."""
    ours = _held("t-1", _item(A), closed=True, close_reason="closed by sync: its work item is gone")
    steps = plan([_item(A, "new")], [ours]).steps
    (only,) = steps
    assert isinstance(only, Warn) and "new" in only.text and "a person decides" in only.text
    assert not any(isinstance(step, Reopen) for step in plan([_item(f"decision:{D1}")], [replace(ours, key=f"decision:{D1}")]).steps)


def test_a_task_whose_work_is_gone_closes_after_its_text_is_refreshed(bd: Bd, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Rule task-follows-its-work: the entry still stands, so the closed task reads as the work the knowledge base states; a claimed
    task says why it was closed; the task of a removed entry closes as it is; the text is printed before the close."""
    _tracked(repo)
    area = "product/inspection/area/inspection"
    plain = bd.create(NewBead("old title", description="old text", labels=(KB,), external_ref=area))
    claimed = bd.create(NewBead("old title", description="old text", labels=(KB,), external_ref="product/app/rule/gone"))
    assert bd.claim(claimed)
    standing = bd.create(NewBead("old title", description="old text", labels=(KB,), external_ref="product/shared/area/shared"))
    assert bd.claim(standing)  # claimed, and its entry still stands
    assert main(["--repo", str(repo)], bd) == 0
    shown = capsys.readouterr().out
    assert f"close {plain} {area}" in shown and "  text | What it achieves:" in shown and "  text | Why:" in shown
    assert main(["--repo", str(repo), "--apply"], bd) == 0
    refreshed, removed = bd.show(plain), bd.show(claimed)
    assert refreshed is not None and refreshed.status == "closed" and refreshed.description.startswith("What it achieves:")
    assert "What the tracker holds." in refreshed.description and refreshed.comment_count == 0  # an untouched task gets no comment
    kept = bd.show(standing)
    assert kept is not None and kept.status == "closed" and kept.description.startswith("What it achieves:")
    assert "claimed or touched" in " ".join(c.text for c in bd.comments(standing))  # refreshed and commented
    assert removed is not None and removed.status == "closed" and removed.description == "old text"  # a removed entry: unrewritten
    assert removed.comment_count == 1 and "claimed or touched" in " ".join(c.text for c in bd.comments(claimed))
    capsys.readouterr()
    assert main(["--repo", str(repo)], bd) == 0  # a second run plans nothing
    assert "0 to create, 0 to rewrite, 0 to close, 0 errors" in capsys.readouterr().out


def test_the_log_is_on_stdout_and_no_comment_is_written_for_a_change(bd: Bd, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Decision sync-log (stdout-and-tracker-history), rule sync-logs-its-changes: a line per create, rewrite and close with the task's
    id and key; a comment on none of them; a task's past text is the tracker's history."""
    _tracked(repo)
    stale = bd.create(NewBead("old title", description="old text", labels=(KB,), external_ref=A))
    gone = bd.create(NewBead("gone", description="d", labels=(KB,), external_ref="product/app/rule/gone"))
    assert main(["--repo", str(repo), "--apply"], bd) == 0
    out = capsys.readouterr().out
    assert f"done rewrite {stale} {A}" in out and f"done close {gone} product/app/rule/gone" in out
    assert all(bead.comment_count == 0 for bead in bd.find(include_closed=True))
    assert bd.history(stale)  # the old text is still there to read


def test_a_decisions_task_without_the_label_is_reported(bd: Bd, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    hand = bd.create(NewBead("Build one: a", description="opened by a session", external_ref=f"decision:{D1}"))
    labelled = bd.create(NewBead("Build two: a", description="ok", labels=(KB,), external_ref=f"decision:{D2}"))
    assert ogy_beads.unlabelled_decisions(bd, KB) and hand in ogy_beads.unlabelled_decisions(bd, KB)[0]
    assert len(ogy_beads.unlabelled_decisions(bd, KB)) == 1 and labelled not in ogy_beads.unlabelled_decisions(bd, KB)[0]
    _tracked(repo)
    assert main(["--repo", str(repo)], bd) == 1
    assert hand in capsys.readouterr().out


def test_a_bd_that_lints_what_it_is_given_reaches_a_fixed_point(repo: Path, bd: Bd, capsys: pytest.CaptureFixture[str]) -> None:
    """The real database refuses a task without a description or acceptance section: apply on such a database, and the
    next dry run plans nothing (the adapter's own section and the body read back never make an endless rewrite)."""
    _task(bd, A)
    bd.create(NewBead("by hand", description="no label"))
    for key, value in (("validation.on-create", "error"), ("validation.on-close", "error"), ("create.require-description", "true")):
        done = subprocess_runner(["bd", "config", "set", key, value], bd.cwd)
        assert done.code == 0, done.err
    _tracked(repo)
    assert main(["--repo", str(repo), "--apply"], bd) == 0, capsys.readouterr().err
    capsys.readouterr()
    assert main(["--repo", str(repo)], bd) == 0
    assert "0 to create, 0 to rewrite, 0 to close, 0 errors" in capsys.readouterr().out


def test_a_touched_task_closed_because_its_work_is_done_says_why() -> None:
    """Decision task-and-work-disagree: a task closed while claimed or touched gets a comment, whether its work is gone or done
    (the entry stands, or a kind file cites the decision)."""
    for key in (A, f"decision:{D1}"):
        item = _item(key, owed=False)
        touched = plan([item], [_held("t-1", item, touched=True)]).steps
        (close,) = touched
        assert isinstance(close, Close) and "claimed or touched" in close.comment
        (quiet,) = plan([replace(item, title="new")], [_held("t-1", item)]).steps
        assert isinstance(quiet, Close) and quiet.comment == "" and quiet.refresh is not None  # untouched: refreshed, no comment
