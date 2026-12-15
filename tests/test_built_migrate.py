"""`ogy migrate` of the built record: an old line is carried by what its entry was when the line was written, so a change made
since shows, by field; a tracked entry with no line gets a baseline; nothing is guessed
(decisions built-line-writer, first-lines-are-baseline)."""

import json
import os
lazy from pathlib import Path

from git_porcelain import run_git
from tests.conftest import IDENTITY, commit
from tests.v1_fixtures import line_for, ogy

from ogy import built, cli
from ogy.target import Target

GO = "product/app/workflow/borrow/step/ask/choice/go"
PAGE, MEMBER, FEE = "product/app/interface/page", "product/app/actor/member", "product/app/quantity/fee"
KB = "docs/kb"
LEND_AT = "software/app/handler/lend"
OLD = "{own: '123456789012', covers: [], sourced: {}}\n"
PAGE_FILE = "product/app/interface/page.yml"


def old_line(repo: Path, address: str = PAGE, source: str = "product/app/interface/page.yml", entry: str = "") -> None:
    """The built line of `address` as an ogy that wrote one hash of everything wrote it, committed. `entry`: the file of the entry
    that is given a proof item first (an entry that needs a proof and names none was stale when the line was written)."""
    if entry:
        file = repo / KB / entry
        file.write_text(file.read_text() + "proof: [tests/test_it.py::test_it]\n")
    path = repo / KB / "built" / source
    path.parent.mkdir(parents=True, exist_ok=True)
    receipts = line_for(Target(repo).read()[1], address, repo).sourced  # what an old line held for the places its entry cites
    path.write_text(f"{address}: {{own: '123456789012', covers: [], sourced: {json.dumps(receipts)}}}\n")
    commit(repo, "built")


def edit(repo: Path, rel: str, old: str, new: str) -> None:
    path = repo / KB / rel
    assert old in path.read_text()
    path.write_text(path.read_text().replace(old, new))
    commit(repo, f"edit {rel}")


def work(repo: Path, address: str) -> list[str]:
    return [line for line in ogy(repo, "work")[1] if f": {address} " in line]


def test_an_old_line_of_an_entry_unchanged_since_is_current_after_migrate(repo: Path) -> None:
    old_line(repo, entry=PAGE_FILE)
    assert any("needs-migration" in line for line in ogy(repo, "check")[1])
    code, lines = ogy(repo, "migrate")
    assert code == cli.OK and f"rewrote the built line of {PAGE}" in lines
    line = built.read_all(repo / KB)[PAGE]
    assert line.how == built.MIGRATED and not line.legacy and list(line.own) == ["form", "says", "serves"]
    assert not work(repo, PAGE)  # the line was current when written and the entry is as it was: no work
    assert not any("needs-migration" in text for text in ogy(repo, "check")[1])
    assert ogy(repo, "migrate")[1] == ["nothing to migrate"]


def test_a_change_made_after_the_line_was_written_shows_on_its_field_alone(repo: Path) -> None:
    old_line(repo, entry=PAGE_FILE)
    edit(repo, "product/app/interface/page.yml", "says: The page.", "says: The page, now longer.")
    ogy(repo, "migrate")
    found = work(repo, PAGE)
    assert len(found) == 1 and found[0].startswith("changed:") and found[0].endswith("moved: own.says"), found


def test_a_change_to_what_an_entry_reads_shows_on_that_input_alone(repo: Path) -> None:
    old_line(repo, LEND_AT, "software/app/handler/lend.yml", entry="software/app/handler/lend.yml")
    edit(repo, "product/app/workflow/borrow.yml", "label: Borrow", "label: Lend")
    ogy(repo, "migrate")
    found = work(repo, LEND_AT)
    assert len(found) == 1 and found[0].startswith("recheck:") and f"input.performs {GO}" in found[0], found  # only what it reads moved


def test_a_reader_is_rechecked_by_what_it_reads_and_not_by_what_that_reads_in_turn(repo: Path) -> None:
    old_line(repo, LEND_AT, "software/app/handler/lend.yml", entry="software/app/handler/lend.yml")
    edit(repo, "product/app/actors.yml", "A person who borrows.", "A person who borrows tools.")  # the actor: three hops from the handler
    ogy(repo, "migrate")
    assert not work(repo, LEND_AT)


def test_an_entry_that_needed_a_proof_and_named_none_when_the_line_was_written_is_deleted_and_stays_unbuilt(repo: Path) -> None:
    old_line(repo)  # the page names no proof item
    code, lines = ogy(repo, "migrate")
    assert code == cli.OK
    assert any(line.startswith(f"deleted the built line of {PAGE}, so it is unbuilt: ") and "stale at birth" in line for line in lines)
    assert PAGE not in built.read_all(repo / KB)  # a blank line would make it `changed`, which a statement could clear
    assert not work(repo, PAGE)[0].startswith("changed:")


def test_a_blank_line_an_earlier_migration_wrote_for_an_entry_with_no_proof_item_is_deleted(repo: Path) -> None:
    path = repo / KB / "built" / "product/app/interface/page.yml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{PAGE}: {{own: {{}}, inputs: {{}}, proofs: {{}}, sourced: {{}}, how: migrated}}\n")
    commit(repo, "blank")
    code, lines = ogy(repo, "migrate")
    assert code == cli.OK and any(line.startswith(f"deleted the built line of {PAGE}, so it is unbuilt: ") for line in lines), lines
    assert PAGE not in built.read_all(repo / KB)
    assert ogy(repo, "migrate")[1] == ["nothing to migrate"] or PAGE not in built.read_all(repo / KB)


def test_the_writer_is_the_commit_that_introduced_the_line_even_across_a_merge(repo: Path) -> None:
    run_git(repo, "checkout", "-q", "-b", "side", ambient=os.environ)
    old_line(repo, entry=PAGE_FILE)  # the line is written on a branch
    run_git(repo, "checkout", "-q", "main", ambient=os.environ)
    edit(repo, PAGE_FILE, "says: The page.", "says: The page, now longer.")  # main edits the entry after the branch left it
    run_git(repo, *IDENTITY, "merge", "-q", "--no-ff", "-m", "merge", "side", ambient=os.environ)
    ogy(repo, "migrate")
    found = work(repo, PAGE)
    assert len(found) == 1 and found[0].endswith("moved: own.says"), found


def test_an_old_line_that_is_not_committed_is_left_and_listed(repo: Path) -> None:
    path = repo / KB / "built/product/app/interface/page.yml"
    path.parent.mkdir(parents=True)
    path.write_text(f"{PAGE}: {OLD}")
    code, lines = ogy(repo, "migrate")
    assert code == cli.OK
    assert any(line.startswith(f"left the old built line of {PAGE}: ") for line in lines)
    assert built.read_all(repo / KB)[PAGE].legacy  # nothing is guessed: it still asks for a migration
    assert any("needs-migration" in line and "built/product/app/interface/page.yml" in line for line in ogy(repo, "check")[1])


def test_first_lines_are_a_baseline_for_carried_entries_and_place_entries_that_name_their_place(repo: Path) -> None:
    code, lines = ogy(repo, "migrate")
    assert code == cli.OK
    record = built.read_all(repo / KB)
    assert record[MEMBER].how == built.BASELINE and record[FEE].how == built.BASELINE
    assert f"first built line of {MEMBER}: baseline, never checked against code" in lines
    assert PAGE not in record  # an interface needs a proof: it is unbuilt until a run writes its line
    assert any(line.startswith(f"unbuilt: {PAGE} ") for line in ogy(repo, "work")[1])
    assert not work(repo, MEMBER) and not work(repo, FEE)
    assert ogy(repo, "migrate")[1] == ["nothing to migrate"]


def test_a_baseline_line_loses_nothing_a_later_edit_makes_work_again(repo: Path) -> None:
    ogy(repo, "migrate")
    commit(repo, "baseline")
    edit(repo, "product/app/quantities.yml", "is: 2", "is: 3")
    snapshot = Target(repo).read()[1]
    fee = snapshot.resolve(FEE)
    assert fee is not None
    assert built.moved(built.read_all(repo / KB)[FEE], snapshot.parts(fee)) == ["own.is"]


def test_status_counts_the_baseline_lines(repo: Path) -> None:
    assert "baseline: 0 built without a run, never checked against code" in ogy(repo, "status")[1]
    ogy(repo, "migrate")
    baseline = sum(1 for line in built.read_all(repo / KB).values() if line.how == built.BASELINE)
    assert baseline > 0
    assert f"baseline: {baseline} built without a run, never checked against code" in ogy(repo, "status")[1]
