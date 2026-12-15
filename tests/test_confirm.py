"""`ogy stamp --confirm`, the one route that replaces a `code:` receipt (rule software/checks/rule/moved-citation-found): its token
names the code as it reads, it prints each receipt replaced and who confirmed, and no other writer of a built line writes a receipt
of code that moved alone; a test id of another language names a test that exists."""

import os
from contextlib import contextmanager
lazy from pathlib import Path

import pytest
from git_porcelain import run_git
from tests.conftest import commit
from tests.test_moved import REPORT, _cite, _line, _rows, _stamp
from tests.test_moved_guards import _changed, _still_changed
from tests.test_writes import put, w
from tests.v1_fixtures import ogy, printed

from ogy import built, cli, confirmed, statement
from ogy.evidencecheck import _absent
from ogy.target import Target
from ogy.writes import files, restore

from tests.test_moved import LEND, LINK, OTHER, RULE  # isort: skip


def _token(repo: Path, rule: str = RULE) -> str:
    """What `ogy work` prints after `--seen` in the row of a code change: a digest of the code receipts old -> new."""
    source, snapshot = Target(repo).read()
    address = snapshot.resolve(rule)
    assert address is not None
    return confirmed.token(
        snapshot, address, confirmed.pairs(snapshot, address, built.read_source(source)[0][str(address)], source.repo_file)
    )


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


def _red_commit_green(repo: Path) -> None:
    """The line the red run took is committed away, and a later green run still gets the receipts back (from the tombstone)."""
    (repo / "r.xml").write_text(REPORT.replace(' name="test_holds" />', ' name="test_holds"><failure message="no" /></testcase>'))
    w(repo, "stamp", "--report", "r.xml")
    (repo / "r.xml").unlink()
    assert RULE not in built.read_all(repo / "docs/kb")
    commit(repo, "red")
    _stamp(repo)


def _red_twice_green(repo: Path) -> None:
    for _ in range(2):
        _red_then_green_red(repo)
    _stamp(repo)


def _red_then_green_red(repo: Path) -> None:
    (repo / "r.xml").write_text(REPORT.replace(' name="test_holds" />', ' name="test_holds"><failure message="no" /></testcase>'))
    w(repo, "stamp", "--report", "r.xml")
    (repo / "r.xml").unlink()


def _statement(repo: Path) -> None:
    assert put(repo, RULE, seen=printed(repo, RULE), says="A late loan costs a fee, always.")[0] == cli.OK
    snapshot = Target(repo).read()[1]
    address = snapshot.resolve(RULE)
    assert address is not None
    code, said = w(repo, "stamp", RULE, "--seen", snapshot.build_hash(address), "--nothing", "the words only", "--where", "tester")
    assert code == cli.OK, said


@pytest.mark.parametrize("writer", [_plain, _paired, _red_then_green, _red_commit_green, _red_twice_green, _statement])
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


def test_moving_the_entry_carries_its_receipts_and_a_migrate_rewrites_none(repo: Path) -> None:
    """The writers that carry a line (`ogy move`, `ogy migrate`) copy the stored receipt: neither clears a code change."""
    _cite(repo)
    stored = _line(repo).sourced
    _changed(repo)
    assert w(repo, "move", RULE, "product/app/rule/late-fee")[0] == cli.OK
    moved = built.read_all(repo / "docs/kb")["product/app/rule/late-fee"]
    assert moved.sourced == stored
    assert w(repo, "migrate")[0] in (cli.OK, cli.FINDINGS)
    assert built.read_all(repo / "docs/kb")["product/app/rule/late-fee"].sourced == stored
    assert any("code changed" in row for row in ogy(repo, "work", "product/app/rule/late-fee")[1])


def test_swapping_a_citation_is_a_row_until_the_confirm_records_the_new_one_and_drops_the_old(repo: Path) -> None:
    """A to B writes no receipt for B and leaves A's: both are work rows, and the confirm is their one route (code and doc alike)."""
    _cite(repo)
    (repo / "notes.md").write_text("# Fee\nThe fee is 3.\n")
    first = commit(repo, "notes")[:12]
    assert put(repo, RULE, seen=printed(repo, RULE), src=[LINK, f"doc:{first}:notes.md#fee"])[0] == cli.OK
    _stamp(repo)
    assert f"doc:{first}:notes.md#fee" in _line(repo).sourced  # a plain addition is recorded by a run
    (repo / "notes.md").write_text("# Fee\nThe fee is 4.\n")
    second = commit(repo, "notes again")[:12]
    swapped = ["code:app.py#other", f"doc:{second}:notes.md#fee"]
    assert put(repo, RULE, seen=printed(repo, RULE), src=swapped)[0] == cli.OK
    _stamp(repo)
    rows = "\n".join(_rows(repo))
    for status, link in [
        ("citation not recorded", swapped[0]),
        ("citation not recorded", swapped[1]),
        ("receipt of an uncited place", LINK),
    ]:
        assert f"{status}: {RULE}" in rows and link in rows, rows
    assert f"receipt of an uncited place: {RULE}" in rows and f"doc:{first}:notes.md#fee" in rows, rows
    assert all(link not in _line(repo).sourced for link in swapped)  # a run recorded neither
    code, said = _confirm(repo)
    assert code == cli.OK, said
    text = "\n".join(said)
    for link in swapped:
        assert f"confirmed {RULE} {link}: (not recorded) -> " in text, text
    assert f"dropped {RULE} {LINK}: " in text and f"dropped {RULE} doc:{first}:notes.md#fee: " in text, text
    assert set(_line(repo).sourced) == set(swapped) and not _rows(repo)


def test_the_token_covers_the_entry_text_so_an_edit_of_the_says_after_reading_makes_it_stale(repo: Path) -> None:
    _cite(repo)
    _changed(repo)
    seen = _token(repo)
    assert put(repo, RULE, seen=printed(repo, RULE), says="A late loan costs a bigger fee.")[0] == cli.OK
    code, said = _confirm(repo, seen=seen)
    assert code != cli.OK and "changed since you saw" in " ".join(said), said
    assert _token(repo) != seen and _confirm(repo)[0] == cli.OK


def test_the_token_covers_every_stored_field_of_the_entry_not_only_its_says(repo: Path) -> None:
    _cite(repo)
    _changed(repo)
    seen = _token(repo)
    assert put(repo, RULE, seen=printed(repo, RULE), title="Another title for the rule")[0] == cli.OK
    assert _token(repo) != seen


def test_a_statement_reads_the_line_it_judges_inside_the_write_lock(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _cite(repo)
    assert put(repo, RULE, seen=printed(repo, RULE), says="A late loan costs a fee, always.")[0] == cli.OK
    snapshot = Target(repo).read()[1]
    address = snapshot.resolve(RULE)
    assert address is not None
    events: list[str] = []
    held = statement.locked

    @contextmanager
    def spy(*args: object, **kwargs: object):
        events.append("enter")
        with held(*args, **kwargs):  # type: ignore[arg-type]
            yield
        events.append("exit")

    read = Target.read

    def reading(self: Target, *args: object, **kwargs: object):
        events.append("read")
        return read(self, *args, **kwargs)

    monkeypatch.setattr(statement, "locked", spy)
    monkeypatch.setattr(Target, "read", reading)
    code, said = w(repo, "stamp", RULE, "--seen", snapshot.build_hash(address), "--nothing", "the words only", "--where", "tester")
    assert code == cli.OK, said
    assert events.index("read") > events.index("enter") and events.index("exit") > events.index("read"), events


_TS_TABLES = (
    "test.each([[1, 2], [3, 4]])('adds %i', (a, b) => {});\n"
    "it.each`\n  a | b\n  ${1} | ${2}\n`('tagged', () => {});\n"
    "describe('group', () => { it.skip('skipped', () => {}); test.concurrent('parallel', async () => {}); });\n"
)
_TSX = (
    "import React from 'react';\nconst view = <div />;\nit('renders', () => { render(<App />); });\nfunction helper() { return <b />; }\n"
)
_RUST = """\
#[cfg(test)]
mod tests {
    #[test]

    fn blank_after() {}

    #[test_case(1, 2 => 3; "one")]
    #[test_case(
        4,
        5 => 9;
        "two"
    )]
    fn many(a: i32, b: i32) -> i32 { a + b }

    // a comment between
    #[test]
    // and another
    fn commented() {}

    fn plain() {}

    #[tokio::test]
    async fn io() {}
}

proptest! {
    #[test]
    fn holds(x in 0..10) { assert!(x < 10); }
}
"""


@pytest.mark.parametrize(
    ("item", "found"),
    [
        ("a.test.ts::adds %i", True),  # a table's name, as the call spells it
        ("a.test.ts::tagged", True),
        ("a.test.ts::skipped", True),
        ("a.test.ts::parallel", True),
        ("a.test.ts::describe > group > parallel", True),
        ("a.test.ts::adds 7", True),  # a table's title prints with the row in its place
        ("a.test.ts::nothing spells this", False),
        ("v.test.tsx::renders", True),  # a tsx file is read with its own grammar
        ("v.test.tsx::helper", True),
        ("v.test.tsx::missing", False),
        ("lib.rs::tests::blank_after", True),
        ("lib.rs::tests::many", True),  # a multi-line #[test_case(..)]
        ("lib.rs::tests::commented", True),
        ("lib.rs::tests::io", True),
        ("lib.rs::tests::plain", False),  # no test attribute
        ("lib.rs::holds", True),  # inside proptest!: read by its name
        ("lib.rs::tests::gone", False),
    ],
)
def test_a_test_id_is_judged_as_the_language_writes_its_tests(item: str, found: bool) -> None:
    files_ = {"a.test.ts": _TS_TABLES, "v.test.tsx": _TSX, "lib.rs": _RUST}
    assert (_absent(item, files_.get) is None) is found, item


def test_a_test_id_is_matched_literally_never_as_an_ast_grep_pattern() -> None:
    plain = {
        "web/a.test.ts": "it('adds', () => {});\nfunction helper() {}\n",
        "x.py": "def test_a():\n    pass\n",
        "l.rs": "#[test]\nfn adds() {}\n",
    }
    assert _absent("web/a.test.ts::$A", plain.get) is not None
    assert _absent("web/a.test.ts::describe > $A", plain.get) is not None
    assert _absent("x.py::$A", plain.get) is not None and _absent("x.py::test_$A", plain.get) is not None
    assert _absent("l.rs::$A", plain.get) is not None


_RED = REPORT.replace(' name="test_holds" />', ' name="test_holds"><failure message="no" /></testcase>')


def _run(repo: Path, report: str) -> None:
    (repo / "r.xml").write_text(report)
    w(repo, "stamp", "--report", "r.xml")
    (repo / "r.xml").unlink()


def test_a_red_run_then_ogy_move_then_a_green_run_keeps_the_receipt_and_the_code_changed_row(repo: Path) -> None:
    """The tombstone of a red run moves with its entry: the writers read it raw, so a move neither leaves it to the orphan sweep
    nor lets the next green run write a fresh receipt of the changed code."""
    _cite(repo)
    stored = _line(repo).sourced
    _changed(repo)
    _run(repo, _RED)
    assert w(repo, "move", RULE, "product/app/rule/late-fee")[0] == cli.OK
    _run(repo, REPORT)
    moved = built.read_all(repo / "docs/kb")["product/app/rule/late-fee"]
    assert moved.sourced == stored
    assert any("code changed" in row for row in ogy(repo, "work", "product/app/rule/late-fee")[1])
    assert not [f for f in (repo / "docs/kb/built").rglob("*.yml") if "how: red" in f.read_text()]  # nothing left behind


def test_a_red_run_then_a_dropped_proof_then_a_migrate_keeps_the_receipt_of_a_tracked_place(repo: Path) -> None:
    """A baseline written by `ogy migrate` for an entry whose line a red run took inherits the tombstone's receipts."""
    h = "software/app/handler/lend"
    (repo / "app.py").write_text(LEND + "\n\n" + OTHER)
    (repo / "tests").mkdir(exist_ok=True)
    (repo / "tests/test_rules.py").write_text("def test_holds():\n    assert 1 == 1\n")
    assert put(repo, h, seen=printed(repo, h), proof=["tests/test_rules.py::test_holds"])[0] == cli.OK
    commit(repo, "c")
    _run(repo, REPORT)
    stored = dict(built.read_all(repo / "docs/kb")[h].sourced)
    _changed(repo)
    _run(repo, _RED)
    assert h not in built.read_all(repo / "docs/kb")
    assert put(repo, h, seen=printed(repo, h), proof=[])[0] == cli.OK
    w(repo, "migrate")
    line = built.read_all(repo / "docs/kb").get(h)
    assert line is None or dict(line.sourced) == stored


def test_no_module_that_writes_built_lines_reads_only_the_reader_view() -> None:
    """The class of the tombstone bugs: a writer that reads lines through the reader view (which hides tombstones) and writes back
    drops or ignores a red run's receipts. Every module that writes built lines also reads the tombstones raw, bar the listed ones."""
    allowed = {
        "built.py": "owns both views",
        "confirm.py": "edits one live line it just refused to confirm without; `built.stamp` keeps every tombstone it does not touch",
        "migrate.py": "writes whole files that `builtmigrate.rebuilt` made, and that reads the tombstones raw",
    }
    writes = ("built.write(", "built.stamp(", "built.unstamp(", "built.entomb(")
    for path in sorted((Path(__file__).parent.parent / "src/ogy").glob("*.py")):
        text = path.read_text()
        if path.name in allowed or not any(call in text for call in writes):
            continue
        assert "built.tombstones(" in text or "built.read_tombstones(" in text, f"{path.name} writes built lines without the raw read"
