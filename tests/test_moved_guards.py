"""What keeps a moved citation honest: a read never writes, an exact move is only one that cannot be another copy, a citation naming
several places is not a gone one, a run never clears `code changed`, a pattern may hold any text, the hook is the same search as
`ogy work` and cheap, and a captured commit is HEAD."""

import io
import json
import os
import time
from pathlib import Path

import pytest
from content_digest import digest_text
from git_porcelain import run_git
from tests.conftest import commit, ogy, printed
from tests.test_moved import _cite, _line, _rows, _stamp, _store
from tests.test_writes import put, w

from ogy import agenthooks, built, cli, evidence, moved, proofreceipt, receipts
from ogy.captured import Capture, parse
from ogy.evidencecheck import _absent
from ogy.mcp_server import _pinned_run
from ogy.target import Target
from ogy.writes import locked

from tests.test_moved import LEND, LINK, OTHER, REPORT, RULE  # isort: skip


def _tree(repo: Path) -> dict[str, bytes]:
    """Every file of the working tree but Git's own, byte for byte."""
    return {
        str(p.relative_to(repo)): p.read_bytes() for p in sorted(repo.rglob("*")) if p.is_file() and ".git" not in p.relative_to(repo).parts
    }


def _hook(repo: Path, monkeypatch: pytest.MonkeyPatch, *files: str) -> list[str]:
    payload = {"tool_name": "Edit", "tool_input": {"file_path": str(repo / files[0])}}
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(payload)))
    code, lines = cli.run(["--repo", str(repo), "agent-hook", "edit"])
    assert code == cli.OK
    return [json.loads(line)["hookSpecificOutput"]["additionalContext"] for line in lines]


def _moved(repo: Path) -> None:
    run_git(repo, "mv", "app.py", "lib.py", ambient=os.environ)
    commit(repo, "rename")


def test_every_read_leaves_the_tree_byte_identical_with_an_exact_move_pending(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _cite(repo)
    _moved(repo)
    assert "exact move" in _rows(repo)[0]
    before = _tree(repo)
    for argv in (["work"], ["work", RULE], ["check"], ["check", "--base", "HEAD~1"], ["status"], ["show", RULE], ["--rev", "HEAD", "work"]):
        ogy(repo, *argv)
        assert _tree(repo) == before, argv
    for event in agenthooks.EVENTS:
        monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps({"tool_input": {"file_path": str(repo / "lib.py")}})))
        cli.run(["--repo", str(repo), "agent-hook", event])
        assert _tree(repo) == before, event
    assert _hook(repo, monkeypatch, "lib.py")
    assert _tree(repo) == before


def test_work_is_read_while_another_session_holds_the_write_lock(repo: Path) -> None:
    _cite(repo)
    _moved(repo)
    with locked(Target(repo), "another session"):
        code, rows = ogy(repo, "work")
    assert code == cli.FINDINGS and any("exact move" in row for row in rows)


def test_the_mcp_work_tool_reads_under_its_read_lock_with_an_exact_move_pending(repo: Path) -> None:
    """The tool runs under the non-re-entrant read lock and says it changes nothing: a re-point inside it would be refused."""
    _cite(repo)
    _moved(repo)
    before = _tree(repo)
    code, rows = _pinned_run(repo, None, ["work"])
    assert code == cli.FINDINGS and any("exact move" in row for row in rows)
    assert _tree(repo) == before


def _fees(repo: Path, files: dict[str, str], link: str) -> None:
    for name, text in files.items():
        (repo / name).write_text(text)
    _cite(repo, link)


def test_an_exact_move_is_not_a_copy_of_code_that_was_already_there(repo: Path) -> None:
    """FEE = 3 in two files: the cited one is removed, the other one was there at the captured commit."""
    _fees(repo, {"fees.py": "FEE = 3\n", "other.py": "FEE = 3\nX = 1\n"}, "code:fees.py#FEE")
    (repo / "fees.py").write_text("RATE = 1\n")
    (repo / "other.py").write_text("FEE = 3\nX = 2\n")
    row = _rows(repo)[0]
    assert "exact move" not in row and "proposed code:other.py#FEE" in row and "already there" in row, row
    _stamp(repo)
    assert "code:fees.py#FEE" in _line(repo).sourced  # nothing was re-pointed


def test_identical_methods_of_two_classes_are_not_a_move_of_one_to_the_other(repo: Path) -> None:
    both = "class A:\n    def close(self):\n        return 1\n\n\nclass B:\n    def close(self):\n        return 1\n"
    _fees(repo, {"svc.py": both}, "code:svc.py#A.close")
    (repo / "svc.py").write_text(both.replace("def close(self):\n        return 1\n\n\nclass B", "pass\n\n\nclass B"))
    row = _rows(repo)[0]
    assert "exact move" not in row and "proposed code:svc.py#B.close" in row, row


def test_a_stale_copy_beside_the_moved_code_leaves_it_for_hands_in_work_and_in_the_hook(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _cite(repo)
    _moved(repo)
    (repo / "old_copy.py").write_text(LEND)  # an untracked copy of the same code
    row = _rows(repo)[0]
    assert "exact move" not in row and "2 places match" in row, row
    said = _hook(repo, monkeypatch, "lib.py")  # the hook is told of one edited file and searches the same
    assert said and "2 places match" in said[0] and "exact move" not in said[0]
    _stamp(repo)
    assert LINK in _line(repo).sourced


def test_a_citation_naming_several_places_is_not_gone_and_nothing_is_searched_for_it(repo: Path) -> None:
    pattern = "code:app.py#fee($A, $B)"
    _cite(repo, pattern)
    (repo / "app.py").write_text(LEND + "\n\ndef again():\n    return fee('x', 4)\n")
    row = _rows(repo)[0]
    assert row.startswith("cited code names several places: " + RULE) and "2 places matching" in row and "searched" not in row, row
    (repo / "pay.py").write_text(LEND)
    assert "searched" not in _rows(repo)[0]
    _stamp(repo)
    assert pattern in _line(repo).sourced


def _changed(repo: Path) -> None:
    (repo / "app.py").write_text(LEND.replace("3", "4") + "\n\n" + OTHER)


def _still_changed(repo: Path) -> bool:
    return any(row.startswith("code changed since captured") and LINK in row for row in _rows(repo))


def test_a_stamp_never_clears_code_changed_by_respelling_the_citation(repo: Path) -> None:
    _cite(repo)
    _changed(repo)
    assert _still_changed(repo)
    assert put(repo, RULE, seen=printed(repo, RULE), src=["code:app.py#fee($A, $B)"])[0] == cli.OK  # the same place, spelled as a pattern
    _stamp(repo)
    assert _still_changed(repo), _rows(repo)
    assert _line(repo).sourced[LINK] == built.read_all(repo / "docs/kb")[RULE].sourced[LINK]


def test_a_stamp_never_clears_code_changed_by_dropping_the_citation_and_naming_it_again(repo: Path) -> None:
    _cite(repo)
    old = _line(repo).sourced[LINK]
    _changed(repo)
    assert put(repo, RULE, seen=printed(repo, RULE), src=["code:app.py#other"])[0] == cli.OK
    _stamp(repo)
    assert put(repo, RULE, seen=printed(repo, RULE), src=[LINK])[0] == cli.OK
    _stamp(repo)
    assert _still_changed(repo) and _line(repo).sourced[LINK] == old


def _confirm(repo: Path, rule: str = RULE) -> tuple[int, list[str]]:
    snapshot = Target(repo).read()[1]
    address = snapshot.resolve(rule)
    assert address is not None
    return w(repo, "stamp", "--confirm", rule, "--seen", snapshot.build_hash(address), "--where", "tester")


def test_a_citation_re_pointed_by_hand_from_a_gone_place_is_cleared_only_by_the_confirm(repo: Path) -> None:
    _cite(repo)
    run_git(repo, "mv", "app.py", "lib.py", ambient=os.environ)
    (repo / "lib.py").write_text(LEND.replace("3", "9") + "\n\n" + OTHER)  # moved and changed: a proposal, named by hand
    assert put(repo, RULE, seen=printed(repo, RULE), src=["code:lib.py#lend"])[0] == cli.OK
    _stamp(repo)
    assert LINK in _line(repo).sourced and _rows(repo)  # a run of the tests writes no receipt of code that moved alone
    code, said = _confirm(repo)
    assert code == cli.OK and any(row.startswith(f"confirmed {RULE} code:lib.py#lend: (not recorded) -> ") for row in said), said
    assert any(row.startswith(f"dropped {RULE} {LINK}: ") for row in said), said
    assert "code:lib.py#lend" in _line(repo).sourced and LINK not in _line(repo).sourced and not _rows(repo)


def test_the_confirm_clears_code_changed_and_prints_each_receipt_it_replaced(repo: Path) -> None:
    _cite(repo)
    old = _line(repo).sourced[LINK]
    _changed(repo)
    _stamp(repo)
    assert _still_changed(repo)  # the advice of the row names the one way out
    assert f"ogy stamp --confirm {RULE} --seen" in "\n".join(ogy(repo, "work", RULE)[1])
    code, said = _confirm(repo)
    new = _line(repo).sourced[LINK]
    assert code == cli.OK and said == [f"confirmed {RULE} {LINK}: {old} -> {new} (by tester)"], said
    assert new != old and not _rows(repo)
    assert _confirm(repo)[1] == [f"{RULE}: nothing to confirm, every receipt of its src is the one read now"]


def test_the_confirm_refuses_a_stale_hash_a_citation_naming_no_place_and_an_unbuilt_entry(repo: Path) -> None:
    _cite(repo)
    assert w(repo, "stamp", "--confirm", RULE, "--seen", "0" * 12, "--where", "tester")[0] != cli.OK
    assert w(repo, "stamp", "--confirm", "product/app/rule/none", "--seen", "x", "--where", "tester")[0] != cli.OK
    assert w(repo, "stamp", "--confirm", RULE)[0] == cli.USAGE
    (repo / "app.py").write_text(OTHER)
    before = _line(repo)
    code, said = _confirm(repo)  # the citation names no place now
    assert code != cli.OK and _line(repo) == before, said


def test_a_line_whose_proofs_did_not_run_adopts_nothing(repo: Path) -> None:
    _cite(repo)
    before = _line(repo)
    _changed(repo)
    assert put(repo, RULE, seen=printed(repo, RULE), src=["code:app.py#fee($A, $B)"])[0] == cli.OK
    (repo / "r.xml").write_text('<testsuites><testsuite><testcase classname="tests.other" name="test_x" /></testsuite></testsuites>')
    w(repo, "stamp", "--report", "r.xml")
    assert _line(repo).sourced == before.sourced


def test_a_proof_of_another_language_is_a_file_digest_and_never_a_crash(repo: Path) -> None:
    source, snapshot = Target(repo).read()
    schemes = snapshot.ontology.declared.evidence
    files = {
        "web/a.test.ts": "it('a', () => {});\n",
        "x_test.go": "package x\nfunc TestX() {}\n",
        "Y.java": "class Y {}\n",
        "lib.rs": "fn z() {}\n",
    }
    for name, text in files.items():
        (repo / name).parent.mkdir(exist_ok=True)
        (repo / name).write_text(text)
        item = f"{name}::{ {'web/a.test.ts': 'a', 'lib.rs': 'z'}.get(name, 'case') }"
        assert proofreceipt.receipt(item, source.repo_file, schemes) == digest_text(text, length=12), item
        assert _absent(item, lambda path, files=files: files.get(path)) is None
        assert (
            proofreceipt.receipt(f"code:{name}#case", lambda path, rev=None, files=files: files.get(path), schemes) == proofreceipt.UNREAD
        )
        assert evidence.lookup(text, name, "case").place is None


def test_a_typo_in_a_ts_or_rust_test_id_is_refused_and_another_language_keeps_file_exists() -> None:
    files = {"web/a.test.ts": "it('adds', () => {});\n", "lib.rs": "#[test]\nfn adds() {}\n", "x_test.go": "func TestX() {}\n"}
    read = files.get
    assert _absent("web/a.test.ts::adds", read) is None and _absent("lib.rs::adds", read) is None
    assert _absent("web/a.test.ts::addz", read) == "web/a.test.ts defines no addz"
    assert _absent("lib.rs::addz", read) == "lib.rs defines no addz"
    assert _absent("x_test.go::anything", read) is None  # a language with no symbol table: the file's being there is all that is read
    assert _absent("gone.ts::adds", read) == "gone.ts is not in the repository"


def test_a_pattern_holding_the_separator_is_one_citation_in_every_row(repo: Path) -> None:
    link = "code:app.py#return $A | $B"
    _cite(repo, link, "def lend(a, b):\n    return a | b\n\n\n" + OTHER)
    (repo / "app.py").write_text(OTHER)
    gone = _rows(repo)[0]
    assert gone.startswith("cited code gone: " + RULE) and f"{link} | no place matches" in gone, gone
    source, snapshot = Target(repo).read()
    row = next(item for item in receipts.sourced(built.read_source(source)[0], snapshot, source.repo_file) if item.address == RULE)
    assert row.link == link and receipts.link_of(row) == link and receipts.what(row) == ""
    assert any(link in line for line in ogy(repo, "work", RULE)[1])
    (repo / "app.py").write_text("def lend(a, b):\n    return a | b | 1\n\n\n" + OTHER)
    assert "code:app.py#return $A | $B" in "\n".join(ogy(repo, "work")[1])


def test_the_hook_ends_at_once_for_an_edit_no_citation_can_depend_on(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _cite(repo)
    (repo / "notes.md").write_text("hello")
    monkeypatch.setattr(Target, "read", lambda *_: (_ for _ in ()).throw(AssertionError("the hook read the knowledge base")))
    assert _hook(repo, monkeypatch, "notes.md") == []


def test_a_run_asks_git_once_per_captured_commit(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    real = moved.Finder._diff
    monkeypatch.setattr(moved.Finder, "_diff", lambda self, commit_: calls.append(commit_) or real(self, commit_))
    code = "def f():\n    return 1\n"
    body = evidence.body_hash(evidence.lookup(code, "a.py", "f").place) or ""
    finder = moved.Finder(repo, lambda path, rev=None: code, list)  # every revision holds the code: the capture is valid
    for _ in range(5):
        finder.search("code:a.py#f", body, Capture("", "0123456789ab"))
    assert calls == ["0123456789ab"]


def test_a_capture_names_a_commit_that_holds_the_body_or_none_and_the_next_stamp_heals_it(repo: Path) -> None:
    """Stamped before the code is committed (g1): no commit is written, never HEAD's; once committed, a stamp fills it in."""
    (repo / "app.py").write_text(LEND)
    (repo / "tests").mkdir()
    (repo / "tests/test_rules.py").write_text("def test_holds():\n    assert True\n")
    rule = {"address": RULE, "says": "A late loan costs a fee.", "src": [LINK], "proof": ["tests/test_rules.py::test_holds"]}
    assert w(repo, "put", json.dumps(rule))[0] == cli.OK
    _stamp(repo)  # the code and the test are not committed yet
    assert parse(_line(repo).captured[LINK]).commit == "" and parse(_line(repo).captured[LINK]).context
    commit(repo, "the code")
    _stamp(repo)
    head = run_git(repo, "rev-parse", "HEAD", ambient=os.environ).strip()
    assert head.startswith(parse(_line(repo).captured[LINK]).commit) and parse(_line(repo).captured[LINK]).commit


def test_a_capture_whose_commit_holds_another_body_is_reported_and_repaired_by_the_stamp(repo: Path) -> None:
    _cite(repo)
    line = _line(repo)
    wrong = run_git(repo, "rev-list", "--max-parents=0", "HEAD", ambient=os.environ).split()[-1][:12]  # a commit that has no app.py
    context = parse(line.captured[LINK]).context
    _store(repo, built.Line(line.own, line.inputs, line.proofs, line.sourced, line.how, captured={LINK: f"{context}@{wrong}"}))
    said = _stamp(repo)
    assert any(row.startswith("capture repaired: ") and RULE in row and wrong in row for row in said), said
    head = run_git(repo, "rev-parse", "HEAD", ambient=os.environ).strip()
    assert head.startswith(parse(_line(repo).captured[LINK]).commit)


def test_two_places_of_one_name_never_make_an_exact_move_to_the_later_one(repo: Path) -> None:
    """A candidate is exact only if its citation reads that very body: the first definition of a name is the one a link finds."""
    _cite(repo)
    (repo / "app.py").write_text(OTHER)
    (repo / "lib.py").write_text("def lend():\n    return 0\n\n\n" + LEND)  # the cited body is the second `lend`: the link reads the first
    run_git(repo, "add", "lib.py", ambient=os.environ)
    commit(repo, "move")
    row = _rows(repo)[0]
    assert "exact move" not in row, row


def test_a_refused_write_leaves_nothing_half_done_and_the_re_point_is_still_said(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _cite(repo)
    _moved(repo)
    before = _tree(repo)
    (repo / "r.xml").write_text(REPORT)
    before = _tree(repo)
    monkeypatch.setattr(built, "stamp", lambda *_, **__: (_ for _ in ()).throw(OSError("refused")))
    with pytest.raises(OSError, match="refused"):
        cli.run(["--repo", str(repo), "stamp", "--report", "r.xml"])
    monkeypatch.undo()
    assert _tree(repo) == before  # the re-point was rolled back with the refused line
    (repo / "r.xml").unlink()
    assert any(row.startswith("re-pointed ") for row in _stamp(repo))


ROOT = Path(__file__).parent.parent


def _read(path: str, rev: str | None = None) -> str | None:
    return (ROOT / path).read_text() if rev is None and (ROOT / path).is_file() else None


def _first_commit() -> str:
    roots = run_git(ROOT, "rev-list", "--max-parents=0", "HEAD", ambient=os.environ).split()
    return roots[-1][:12] if roots else ""


def test_the_search_finds_where_a_place_went_in_this_repository_and_how_long_it_takes() -> None:
    """A place cited at the first commit under a path that no longer exists: the search since then finds its one new home."""
    first = _first_commit()
    place = evidence.lookup(_read("src/ogy/evidence.py") or "", "src/ogy/evidence.py", "lookup").place
    if not first or place is None:
        pytest.skip("no history to search or no place to find")
    body = evidence.body_hash(place) or ""
    finder = moved.Finder(ROOT, _read, lambda: [str(p.relative_to(ROOT)) for p in (ROOT / "src").rglob("*.py")])
    started = time.perf_counter()
    since = finder.search("code:src/ogy/evidence_before.py#lookup", body, Capture("", first))
    narrow = time.perf_counter() - started
    started = time.perf_counter()
    every = moved.Finder(ROOT, _read, lambda: [str(p.relative_to(ROOT)) for p in (ROOT / "src").rglob("*.py")]).search(
        "code:src/ogy/evidence_before.py#lookup", body, None
    )
    wide = time.perf_counter() - started
    print(f"\nmoved-citation search on this repository: since the first commit {narrow:.2f}s, every python file {wide:.2f}s")
    assert since.found == ("code:src/ogy/evidence.py#lookup",) and since.kind in {moved.EXACT, moved.PROPOSED}
    assert every.found == since.found and "no captured commit" in every.searched and every.kind == moved.PROPOSED
    assert narrow < 30 and wide < 30  # an order of magnitude only: the diff is one call and every file is read once
