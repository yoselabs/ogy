"""`ogy stamp --confirm`, the one route that replaces a `code:` receipt (rule software/checks/rule/moved-citation-found): its token
names the code as it reads, it prints each receipt replaced and who confirmed, and no other writer of a built line writes a receipt
of code that moved alone; a test id of another language names a test that exists."""

import os
lazy from pathlib import Path

import pytest
from git_porcelain import run_git
from tests.conftest import ogy, printed
from tests.test_moved import REPORT, _cite, _line, _rows, _stamp
from tests.test_moved_guards import _changed, _still_changed
from tests.test_writes import put, w

from ogy import built, cli, confirmed
from ogy.evidencecheck import _absent
from ogy.target import Target
from ogy.writes import files, restore

from tests.test_moved import LEND, LINK, OTHER, RULE  # isort: skip


def _token(repo: Path, rule: str = RULE) -> str:
    """What `ogy work` prints after `--seen` in the row of a code change: a digest of the code receipts old -> new."""
    source, snapshot = Target(repo).read()
    address = snapshot.resolve(rule)
    assert address is not None
    return confirmed.token(address, confirmed.pairs(snapshot, address, built.read_source(source)[0][str(address)], source.repo_file))


def _confirm(repo: Path, rule: str = RULE, seen: str | None = None) -> tuple[int, list[str]]:
    return w(repo, "stamp", "--confirm", rule, "--seen", seen or _token(repo, rule), "--where", "tester")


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
    assert f"ogy stamp --confirm {RULE} --seen {_token(repo)} --where <who>" in "\n".join(ogy(repo, "work", RULE)[1])
    code, said = _confirm(repo)
    new = _line(repo).sourced[LINK]
    assert code == cli.OK and said == [f"confirmed {RULE} {LINK}: {old} -> {new} (by tester)"], said
    assert new != old and not _rows(repo)
    assert _line(repo).confirmed == {LINK: "tester"}  # who said it stays on the line
    assert _confirm(repo)[1] == [f"{RULE}: nothing to confirm, every code receipt of its src is the one read now"]


def test_the_confirm_refuses_a_stale_hash_a_citation_naming_no_place_and_an_unbuilt_entry(repo: Path) -> None:
    _cite(repo)
    assert w(repo, "stamp", "--confirm", RULE, "--seen", "0" * 12, "--where", "tester")[0] != cli.OK
    assert w(repo, "stamp", "--confirm", "product/app/rule/none", "--seen", "x", "--where", "tester")[0] != cli.OK
    assert w(repo, "stamp", "--confirm", RULE)[0] == cli.USAGE
    (repo / "app.py").write_text(OTHER)
    before = _line(repo)
    code, said = _confirm(repo)  # the citation names no place now
    assert code != cli.OK and _line(repo) == before, said


def test_a_confirm_after_a_further_code_edit_is_refused_and_the_row_names_the_new_token(repo: Path) -> None:
    _cite(repo)
    _changed(repo)
    seen = _token(repo)
    (repo / "app.py").write_text(LEND.replace("3", "5") + "\n\n" + OTHER)  # edited after the row was read
    code, said = _confirm(repo, seen=seen)
    assert code != cli.OK and "changed since you saw" in " ".join(said), said
    assert _line(repo).sourced[LINK] != ""  # nothing was written
    assert _token(repo) != seen and f"--seen {_token(repo)}" in "\n".join(ogy(repo, "work", RULE)[1])
    assert _confirm(repo)[0] == cli.OK


def test_a_confirm_names_the_worktree_and_keeps_the_document_and_proof_receipts(repo: Path) -> None:
    _cite(repo)
    _changed(repo)
    before = _line(repo)
    assert w(repo, "--rev", "HEAD", "stamp", "--confirm", RULE, "--seen", _token(repo), "--where", "t")[0] != cli.OK
    assert _confirm(repo)[0] == cli.OK
    after = _line(repo)
    assert after.proofs == before.proofs and after.own == before.own and after.confirmed == {LINK: "tester"}


def _plain(repo: Path) -> None:
    _stamp(repo)


def _paired(repo: Path) -> None:
    """The entry's words and its test move together: the one write that adopts what the entry reads now."""
    (repo / "tests/test_rules.py").write_text("def test_holds():\n    assert 1 == 1\n")
    assert put(repo, RULE, seen=printed(repo, RULE), says="A late loan costs a fee, always.")[0] == cli.OK
    _stamp(repo)


def _red_then_green(repo: Path) -> None:
    (repo / "r.xml").write_text(REPORT.replace(' name="test_holds" />', ' name="test_holds"><failure message="no" /></testcase>'))
    w(repo, "stamp", "--report", "r.xml")
    (repo / "r.xml").unlink()
    assert RULE not in built.read_all(repo / "docs/kb")  # the red run took the line
    _stamp(repo)


def _statement(repo: Path) -> None:
    assert put(repo, RULE, seen=printed(repo, RULE), says="A late loan costs a fee, always.")[0] == cli.OK
    snapshot = Target(repo).read()[1]
    address = snapshot.resolve(RULE)
    assert address is not None
    code, said = w(repo, "stamp", RULE, "--seen", snapshot.build_hash(address), "--nothing", "the words only", "--where", "tester")
    assert code == cli.OK, said


@pytest.mark.parametrize("writer", [_plain, _paired, _red_then_green, _statement])
def test_no_writer_of_a_built_line_but_the_confirm_replaces_a_code_receipt(repo: Path, writer: object) -> None:
    """The class: every writer is run with the cited code changed under the stored receipt, and none of them clears it."""
    _cite(repo)
    stored = _line(repo).sourced
    _changed(repo)
    assert callable(writer)
    writer(repo)
    assert _line(repo).sourced == stored, writer.__name__
    assert _still_changed(repo)
    assert _confirm(repo)[0] == cli.OK and _line(repo).sourced != stored and not _rows(repo)


def test_a_restore_keeps_a_file_with_crlf_line_ends_byte_for_byte(repo: Path) -> None:
    _cite(repo)
    target = Target(repo)
    path = next((repo / "docs/kb/built").rglob("*.yml"))
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    before = files(target)
    path.write_bytes(b"changed\n")
    restore(target, before)
    assert b"\r\n" in path.read_bytes() and path.read_bytes().decode() == before[path.relative_to(repo / "docs/kb").as_posix()]


def test_a_typo_in_a_ts_or_rust_test_id_is_refused_and_another_language_keeps_file_exists() -> None:
    files_ = {
        "web/a.test.ts": "it('adds', () => {});\ntest.each([1])('rows', () => {});\nfunction helper() {}\n",
        "lib.rs": (
            "mod tests {\n    #[test]\n    fn adds() {}\n    fn helper() {}\n    #[tokio::test]\n    async fn io() {}\n}\n"
            "#[test]\nfn top() {}\n"
        ),
        "x_test.go": "func TestX() {}\n",
    }
    read = files_.get
    assert _absent("web/a.test.ts::adds", read) is None and _absent("web/a.test.ts::describe > adds", read) is None
    assert _absent("web/a.test.ts::addz", read) is not None and _absent("web/a.test.ts::add", read) is not None  # a part is no name
    assert _absent("web/a.test.ts::helper", read) is None  # a function of that name
    assert (
        _absent("lib.rs::tests::adds", read) is None and _absent("lib.rs::tests::io", read) is None and _absent("lib.rs::top", read) is None
    )
    assert _absent("lib.rs::adds", read) is not None  # the path through the module is part of the name
    assert _absent("lib.rs::tests::helper", read) is not None  # a function with no test attribute is no test
    assert _absent("lib.rs::tests::addz", read) is not None
    assert _absent("x_test.go::anything", read) is None  # a language with no symbol table: the file's being there is all that is read
    assert _absent("gone.ts::adds", read) == "gone.ts is not in the repository"
