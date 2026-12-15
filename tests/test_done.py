"""Done, computed over built lines by one function (decision software/ontology/decision/done-is-rolled-up, answered
computed-over-lines), and a brief that opens with the change (software/cli/decision/work-brief, answered brief-leads-with-the-change)."""

import json
from dataclasses import replace
lazy from pathlib import Path

from tests.conftest import commit
from tests.test_writes import w
from tests.v1_fixtures import line_for, ogy, seen

from ogy import built, cli, ops
from ogy.done import Standing, tally
from ogy.receipts import Status, Work
from ogy.target import Target
lazy from ogy.model import Address
lazy from ogy.snapshot import Snapshot

WF, FEE, PAGE = "product/app/workflow/borrow", "product/app/quantity/fee", "product/app/interface/page"
GOAL, CAP = "product/app/goal/share", "product/app/capability/lend"
KB = "docs/kb"
SRC = "code:app.py#lend"


def snapshot_of(repo: Path) -> Snapshot:
    return Target(repo).read()[1]


def at(snapshot: Snapshot, text: str) -> Address:
    found = snapshot.resolve(text)
    assert found is not None
    return found


def units(snapshot: Snapshot, text: str) -> list[Address]:
    return sorted(a for a in snapshot.entries if str(a).startswith(text) and snapshot.tracked(a))


def line(snapshot: Snapshot, address: Address, how: str = built.RUN, repo: Path | None = None) -> built.Line:
    """A current line: the proofs hold the receipt `r`, and the citations the receipts of the files of `repo` (none read without one)."""
    parts = snapshot.parts(address)
    return built.Line(parts.own, parts.inputs, dict.fromkeys(parts.proofs, "r"), line_for(snapshot, address, repo).sourced, how)


def lines(snapshot: Snapshot, text: str, how: str = built.RUN) -> dict[str, built.Line]:
    return {str(a): line(snapshot, a, how) for a in units(snapshot, text)}


def parts_of(rows: list[str]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    now = "entry"
    for row in rows:
        if row.endswith(":") and not row.startswith(" "):
            now = row[:-1]
        elif row.strip():
            found.setdefault(now, []).append(row.strip())
    return found


def fee_is_three(repo: Path, *, built_rows: bool = False) -> None:
    ogy(repo, "migrate")
    if built_rows:  # the rows that read the fee get a line, as a green run writes it
        now = snapshot_of(repo)
        for address in units(now, WF):
            built.stamp(repo / KB, now.entries[address].path, str(address), line(now, address, repo=repo))
    commit(repo, "baseline")
    path = repo / KB / "product/app/quantities.yml"
    path.write_text(path.read_text().replace("is: 2", "is: 3"))
    commit(repo, "fee 3")


def test_an_entry_is_done_only_when_every_tracked_part_has_a_current_line(repo: Path) -> None:
    now = snapshot_of(repo)
    record = lines(now, WF)
    assert len(record) > 2  # the workflow, its step, its rows
    assert Standing(now, record, []).of(at(now, WF)).done
    gone = dict(list(record.items())[1:])  # one part has no line
    found = Standing(now, gone, []).of(at(now, WF))
    assert not found.done and found.open == ((at(now, next(iter(record))), "no line"),)


def test_a_part_that_owes_an_item_or_moved_since_its_line_keeps_the_entry_open(repo: Path) -> None:
    now = snapshot_of(repo)
    record = lines(now, WF)
    row = units(now, WF)[-1]
    owed = Standing(now, record, [Work(str(row), Status.UNSTATED, "", None)]).of(at(now, WF))
    assert not owed.done and owed.open[0][0] == row and "owes unstated" in owed.open[0][1]
    stale = {**record, str(row): replace(record[str(row)], own={"says": "an older hash"})}
    moved = Standing(now, stale, []).of(at(now, WF))
    assert not moved.done and moved.open[0][1].startswith("moved: own.")


def test_work_on_a_removed_part_reopens_the_entry_it_was_under(repo: Path) -> None:
    now = snapshot_of(repo)
    gone = Work(f"{WF}/step/gone", Status.REMOVED, "", None, "x")
    assert not Standing(now, lines(now, WF), [gone]).of(at(now, WF)).done
    elsewhere = Work(f"{PAGE}/step/gone", Status.REMOVED, "", None, "x")
    assert Standing(now, lines(now, WF), [elsewhere]).of(at(now, WF)).done


def test_a_line_of_the_old_format_is_an_unknown_state_and_never_done(repo: Path) -> None:
    now = snapshot_of(repo)
    record = lines(now, WF)
    record[next(iter(record))] = built.Line(old="123456789012")
    found = Standing(now, record, []).of(at(now, WF))
    assert not found.done and "old format" in found.open[0][1]


def test_baseline_lines_count_as_current_apart(repo: Path) -> None:
    now = snapshot_of(repo)
    record = lines(now, WF)
    first = next(iter(record))
    record[first] = replace(record[first], how=built.BASELINE)
    found = Standing(now, record, []).of(at(now, WF))
    assert found.done and found.unchecked == 1 and "never checked" in found.says
    assert Standing(now, lines(now, WF), []).of(at(now, WF)).unchecked == 0


def test_an_entry_with_nothing_tracked_under_it_is_not_known_to_be_done(repo: Path) -> None:
    now = snapshot_of(repo)
    bare = next(a for a in sorted(now.entries) if not units(now, str(a)) and not now.tracked(a))
    found = Standing(now, {}, []).of(bare)
    assert not found.done and found.parts == 0 and "not known" in found.says


def test_a_reason_is_done_through_what_follows_it(repo: Path) -> None:
    records = [
        {"address": GOAL, "says": "Neighbours share.", "src": [SRC]},
        {"address": CAP, "says": "Lend tools.", "realizes": [GOAL], "src": [SRC]},
        {"address": WF, "realizes": [CAP], "seen": seen(repo, WF)},
    ]
    code, said = w(repo, "put", json.dumps(records))
    assert code == cli.OK, said
    commit(repo, "chain")
    now = snapshot_of(repo)
    record = {**lines(now, WF), **lines(now, CAP), **lines(now, GOAL)}
    full = Standing(now, record, []).of(at(now, GOAL))
    assert full.done and full.parts == len(record)  # goal, capability, workflow, its steps and rows
    without = {key: value for key, value in record.items() if key != f"{WF}/step/ask"}
    assert not Standing(now, without, []).of(at(now, GOAL)).done  # a step under the workflow under the capability reopens the goal
    by_kind = {item.kind: item for item in tally(now, record, [], lambda _: True)}
    assert by_kind["goal"].done == 1 and by_kind["capability"].total == 1 and by_kind["workflow"].done == 1


def test_status_prints_done_per_kind_from_the_same_function(repo: Path) -> None:
    code, printed = ogy(repo, "status")
    assert code == cli.OK and "done workflow: 0 of 1" in printed
    now = snapshot_of(repo)
    for address in units(now, WF):
        built.stamp(repo / KB, now.entries[address].path, str(address), line(now, address, repo=repo))
    commit(repo, "lines")
    after = snapshot_of(repo)
    done = Standing(after, built.read_all(repo / KB), ops.run_work(Target(repo)).value).of(at(after, WF)).done
    assert (ogy(repo, "status")[1].count("done workflow: 1 of 1") == 1) == done


def test_a_changed_items_brief_opens_with_the_field_that_moved_then_what_clears_it_then_the_rest(repo: Path) -> None:
    fee_is_three(repo, built_rows=True)  # the rows that read the fee have lines: only then does the change cause rechecks
    found = parts_of(ogy(repo, "work", FEE)[1])
    assert list(found)[:4] == ["entry", "change", "clears", "marks"], list(found)
    assert found["change"][0].startswith("field is") and "was: 2" in found["change"][0] and "now: 3" in found["change"][0]
    assert f"ogy stamp {FEE} --seen " in found["clears"][0]
    assert any("recheck" in row for row in found["marks"])  # the rechecks it caused sit in the lead
    assert list(found).index("work") > list(found).index("marks") and "built" in found


def test_a_recheck_brief_names_the_input_that_moved_and_the_entry_it_waits_for(repo: Path) -> None:
    fee_is_three(repo, built_rows=True)
    reader = next(row.split(": ")[1].split(" ")[0] for row in ogy(repo, "work")[1] if row.startswith("recheck:"))
    found = parts_of(ogy(repo, "work", reader)[1])
    assert found["change"][0].startswith("input ") and FEE in found["change"][0]
    assert "waits for" in found["change"][0] or "origin is in order" in found["change"][0]
    assert "green run" in found["clears"][0]


def test_an_unbuilt_items_brief_has_no_change_lead(repo: Path) -> None:
    found = parts_of(ogy(repo, "work", PAGE)[1])
    assert "change" not in found and list(found)[:2] == ["entry", "work"]


def test_a_removed_entrys_brief_says_what_its_line_still_names(repo: Path) -> None:
    now = snapshot_of(repo)
    page = at(now, PAGE)
    built.stamp(repo / KB, now.entries[page].path, PAGE, line(now, page, repo=repo))
    commit(repo, "page line")
    (repo / KB / "product/app/interface/page.yml").unlink()
    commit(repo, "page gone")
    code, rows = ogy(repo, "work", PAGE)
    found = parts_of(rows)
    assert code == cli.FINDINGS and rows[0].startswith(f"brief of {PAGE} (removed)")
    assert list(found)[:3] == ["entry", "change", "clears"] and "is not built" in found["clears"][0]
