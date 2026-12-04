"""`ogy migrate` of the built record: an old line is carried by what its entry was when the line was written, so a change made
since shows, by field; a tracked entry with no line gets a baseline; nothing is guessed
(decisions built-line-writer, first-lines-are-baseline)."""

lazy from pathlib import Path

from tests.conftest import commit, ogy

from ogy import built, cli
from ogy.target import Target

GO = "product/app/workflow/borrow/step/ask/choice/go"
PAGE, MEMBER, FEE = "product/app/interface/page", "product/app/actor/member", "product/app/quantity/fee"
KB = "docs/kb"
OLD = "{own: '123456789012', covers: [], sourced: {}}\n"


def old_line(repo: Path, address: str = PAGE, source: str = "product/app/interface/page.yml") -> None:
    """The built line of `address` as an ogy that wrote one hash of everything wrote it, committed."""
    path = repo / KB / "built" / source
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{address}: {OLD}")
    commit(repo, "built")


def edit(repo: Path, rel: str, old: str, new: str) -> None:
    path = repo / KB / rel
    assert old in path.read_text()
    path.write_text(path.read_text().replace(old, new))
    commit(repo, f"edit {rel}")


def work(repo: Path, address: str) -> list[str]:
    return [line for line in ogy(repo, "work")[1] if f": {address} " in line]


def test_an_old_line_of_an_entry_unchanged_since_is_current_after_migrate(repo: Path) -> None:
    old_line(repo)
    assert any("needs-migration" in line for line in ogy(repo, "check")[1])
    code, lines = ogy(repo, "migrate")
    assert code == cli.OK and f"rewrote the built line of {PAGE}" in lines
    line = built.read_all(repo / KB)[PAGE]
    assert line.how == built.MIGRATED and not line.legacy and list(line.own) == ["form", "says", "serves"]
    assert not work(repo, PAGE)  # the line was current when written and the entry is as it was: no work
    assert not any("needs-migration" in text for text in ogy(repo, "check")[1])
    assert ogy(repo, "migrate")[1] == ["nothing to migrate"]


def test_a_change_made_after_the_line_was_written_shows_on_its_field_alone(repo: Path) -> None:
    old_line(repo)
    edit(repo, "product/app/interface/page.yml", "says: The page.", "says: The page, now longer.")
    ogy(repo, "migrate")
    found = work(repo, PAGE)
    assert len(found) == 1 and found[0].startswith("changed:") and found[0].endswith("moved: own.says"), found


def test_a_change_to_what_an_entry_reads_shows_on_that_input_alone(repo: Path) -> None:
    old_line(repo, GO, "product/app/workflow/borrow.yml")
    edit(repo, "product/app/actors.yml", "A person who borrows.", "A person who borrows tools.")
    ogy(repo, "migrate")
    found = work(repo, GO)
    step = GO.rsplit("/choice/", 1)[0]  # the step reads the actor, and the choice reads its step: two inputs, no field
    assert len(found) == 1 and found[0].startswith("changed:") and found[0].endswith(f"moved: input.^ {step}, input.on {MEMBER}"), found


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
