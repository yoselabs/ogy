"""A cited place that moved is found again (rule software/checks/rule/moved-citation-found): a context hash and the commit are kept
beside the body hash, `ogy work` tells a gone place from a changed one, an exact move is re-pointed and said, any other is a
proposal naming what clears it, and the agent hook says it right after the edit."""

import io
import json
import os
import time
from pathlib import Path

from git_porcelain import run_git
from tests.conftest import commit, ogy
from tests.test_writes import w
lazy import pytest

from ogy import built, cli, moved
from ogy.captured import parse
from ogy.hookedit import edited
from ogy.target import Target

RULE = "product/app/rule/late"
LINK = "code:app.py#lend"
TESTS = "def test_holds():\n    assert True\n"
LEND = "def lend():\n    return fee('late', 3)\n"
OTHER = "def other():\n    return 1\n"
REPORT = '<testsuites><testsuite><testcase classname="tests.test_rules" name="test_holds" /></testsuite></testsuites>'


def _cite(repo: Path, link: str = LINK) -> None:
    """A rule that cites `link`, proved and stamped, and committed: what a project has before the code moves."""
    (repo / "app.py").write_text(LEND + "\n\n" + OTHER)
    (repo / "tests").mkdir(exist_ok=True)
    (repo / "tests/test_rules.py").write_text(TESTS)
    rule = {"address": RULE, "says": "A late loan costs a fee.", "src": [link], "proof": ["tests/test_rules.py::test_holds"]}
    assert w(repo, "put", json.dumps(rule))[0] == cli.OK
    commit(repo, "code")
    (repo / "r.xml").write_text(REPORT)
    code, lines = w(repo, "stamp", "--report", "r.xml")
    assert code == cli.OK, lines
    (repo / "r.xml").unlink()
    commit(repo, "stamped")


def _line(repo: Path) -> built.Line:
    return built.read_all(repo / "docs/kb")[RULE]


def _rows(repo: Path, *flags: str) -> list[str]:
    return [row for row in ogy(repo, *flags, "work")[1] if RULE in row or "re-pointed" in row]


def _path(repo: Path) -> str:
    """The knowledge-base file of the rule: where its built line is kept."""
    snapshot = Target(repo).read()[1]
    return snapshot.entries[next(a for a in snapshot.entries if str(a) == RULE)].path


def _store(repo: Path, line: built.Line) -> None:
    built.stamp(repo / "docs/kb", _path(repo), RULE, line)


def test_stamping_keeps_the_context_hash_and_the_commit_beside_the_body_hash(repo: Path) -> None:
    _cite(repo)
    line = _line(repo)
    head = run_git(repo, "rev-parse", "HEAD~1", ambient=os.environ).strip()  # the commit that held the code when it was stamped
    capture = parse(line.captured[LINK])
    assert len(capture.context) == 12 and line.sourced[LINK] != capture.context
    assert head.startswith(capture.commit) and len(capture.commit) == 12


def test_a_line_written_before_captures_gets_them_from_the_stamp_and_its_body_hash_stays(repo: Path) -> None:
    """How a stored citation gains the new fields: through the stamp, never by hand."""
    _cite(repo)
    old = _line(repo)
    bare = built.Line(old.own, old.inputs, old.proofs, old.sourced, old.how)
    _store(repo, bare)
    assert _line(repo).captured == {}
    (repo / "r.xml").write_text(REPORT)
    assert w(repo, "stamp", "--report", "r.xml")[0] == cli.OK
    again = _line(repo)
    assert again.sourced == old.sourced
    assert parse(again.captured[LINK]).context == parse(old.captured[LINK]).context  # the commit is the one HEAD is now


def test_a_gone_place_and_a_changed_one_are_told_apart(repo: Path) -> None:
    _cite(repo)
    (repo / "app.py").write_text(LEND.replace("3", "4") + "\n\n" + OTHER)
    assert _rows(repo)[0].startswith("code changed since captured: " + RULE)
    (repo / "app.py").write_text(OTHER)
    gone = _rows(repo)[0]
    assert gone.startswith("cited code gone: " + RULE) and "no place matches" in gone


def test_an_exact_move_is_repointed_by_ogy_and_said(repo: Path) -> None:
    _cite(repo)
    run_git(repo, "mv", "app.py", "lib.py", ambient=os.environ)
    commit(repo, "rename")
    said = _rows(repo)
    assert any(row.startswith("re-pointed ") and RULE in row and f"{LINK} -> code:lib.py#lend" in row for row in said), said
    assert any("searched since commit" in row for row in said)
    assert not any(row.startswith(("cited code gone", "code changed")) for row in said)
    assert "code:lib.py#lend" in _line(repo).sourced and LINK not in _line(repo).sourced
    assert "code:lib.py#lend" in _line(repo).captured
    assert ogy(repo, "check")[0] == cli.OK
    assert not _rows(repo)


def test_code_cut_and_pasted_into_a_new_file_is_found_by_its_body(repo: Path) -> None:
    _cite(repo)
    (repo / "app.py").write_text(OTHER)
    (repo / "pay.py").write_text(LEND)  # the same code in a new file, untracked
    said = _rows(repo)
    assert any(f"{LINK} -> code:pay.py#lend" in row for row in said), said


def test_a_move_with_a_changed_body_is_a_proposal_that_names_what_clears_it(repo: Path) -> None:
    _cite(repo)
    run_git(repo, "mv", "app.py", "lib.py", ambient=os.environ)
    (repo / "lib.py").write_text(LEND.replace("3", "9") + "\n\n" + OTHER)
    row = _rows(repo)[0]
    assert row.startswith("cited code moved: " + RULE) and "proposed code:lib.py#lend" in row
    assert f"clears when the src of {RULE} names code:lib.py#lend" in row and "just stamp" in row
    assert LINK in _line(repo).sourced  # a proposal is never written


def test_several_places_or_none_leave_a_row_for_hands(repo: Path) -> None:
    _cite(repo)
    (repo / "app.py").write_text(OTHER)
    (repo / "a.py").write_text(LEND)
    (repo / "b.py").write_text(LEND)
    row = _rows(repo)[0]
    assert row.startswith("cited code gone: ") and "2 places match" in row
    (repo / "a.py").unlink()
    (repo / "b.py").unlink()
    assert "no place matches" in _rows(repo)[0]


def test_a_captured_commit_that_is_gone_searches_every_file_of_the_language_and_says_so(repo: Path) -> None:
    _cite(repo)
    line = _line(repo)
    capture = parse(line.captured[LINK])
    gone = built.Line(line.own, line.inputs, line.proofs, line.sourced, line.how, captured={LINK: f"{capture.context}@0123456789ab"})
    _store(repo, gone)
    run_git(repo, "mv", "app.py", "lib.py", ambient=os.environ)
    said = _rows(repo)
    assert any(
        "code:lib.py#lend" in row and "in every python file, because its captured commit 0123456789ab is gone" in row for row in said
    ), said


def test_a_commit_is_read_never_written(repo: Path) -> None:
    _cite(repo)
    run_git(repo, "mv", "app.py", "lib.py", ambient=os.environ)
    commit(repo, "rename")
    rows = _rows(repo, "--rev", "HEAD")
    assert any(row.startswith("cited code moved: " + RULE) and "proposed code:lib.py#lend: the same body" in row for row in rows), rows
    assert LINK in _line(repo).sourced


def test_the_edit_hook_says_what_the_edit_broke_and_where_it_went(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _cite(repo)
    (repo / "app.py").write_text(OTHER)
    (repo / "lib.py").write_text(LEND.replace("3", "9"))
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps({"tool_name": "Edit", "tool_input": {"file_path": str(repo / "lib.py")}})))
    code, lines = cli.run(["--repo", str(repo), "agent-hook", "edit"])
    assert code == cli.OK and len(lines) == 1
    said = json.loads(lines[0])["hookSpecificOutput"]
    assert said["hookEventName"] == "PostToolUse"
    assert f"gone: {RULE} {LINK}: proposed code:lib.py#lend" in said["additionalContext"]


def test_the_edit_hook_is_silent_for_an_edit_that_breaks_nothing(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _cite(repo)
    (repo / "notes.md").write_text("hello")
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps({"tool_input": {"file_path": str(repo / "notes.md")}})))
    assert cli.run(["--repo", str(repo), "agent-hook", "edit"]) == (cli.OK, [])
    monkeypatch.setattr("sys.stdin", io.StringIO("not json"))
    assert cli.run(["--repo", str(repo), "agent-hook", "edit"]) == (cli.OK, [])


def test_a_codex_patch_names_the_files_it_edits(repo: Path) -> None:
    patch = "*** Begin Patch\n*** Update File: src/a.py\n*** Add File: b.py\n*** End Patch"
    assert edited(json.dumps({"tool_input": {"command": patch}}), repo) == ["src/a.py", "b.py"]
    assert edited(json.dumps({"tool_input": {"file_path": "/elsewhere/x.py"}}), repo) == []


def _read(path: str, rev: str | None = None) -> str | None:
    root = Path(__file__).parent.parent
    return (root / path).read_text() if rev is None and (root / path).is_file() else None


def test_the_search_of_a_moved_place_in_this_repository_is_fast() -> None:
    """The time a search takes on this repository: the diff since a commit far back, and every touched file read. Printed with -s."""
    root = Path(__file__).parent.parent
    base = run_git(root, "rev-list", "--max-count=1", "--skip=200", "HEAD", ambient=os.environ).strip() or "HEAD"
    link = "code:src/ogy/nowhere.py#vanished"
    started = time.perf_counter()
    found = moved.search(
        root,
        link,
        "0" * 12,
        parse(f"{'0' * 12}@{base[:12]}"),
        read=_read,
        paths=list,
    )
    narrow = time.perf_counter() - started
    everything = time.perf_counter()
    moved.search(
        root,
        link,
        "0" * 12,
        None,
        read=_read,
        paths=lambda: sorted(str(p.relative_to(root)) for p in (root / "src").rglob("*.py")),
    )
    wide = time.perf_counter() - everything
    print(f"\nmoved-citation search on this repository: since a commit 200 back {narrow:.2f}s, every python file of src {wide:.2f}s")
    assert found.kind == moved.NONE and narrow < 10 and wide < 20
