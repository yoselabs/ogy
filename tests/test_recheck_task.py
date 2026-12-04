"""A recheck is listed in its change's task, never a task of its own (decision product/inspection/decision/recheck-is-a-task,
answered inside-the-change-task): the change's task lists the rechecks it caused now; a recheck that went red leaves that list and
its entry, now unbuilt, is an item of its own; a task a runner holds for a recheck's key closes."""

lazy from pathlib import Path

from tests.conftest import commit
from tests.test_done import FEE, KB, fee_is_three, line, parts_of, snapshot_of

from ogy import built, ops, tracker
from ogy.marks import caused, reach
from ogy.receipts import Status
from ogy.target import Target


def wanted(repo: Path, held: frozenset[str] = frozenset()) -> dict[str, tracker.Item]:
    now = snapshot_of(repo)
    record = built.read_all(repo / KB)
    return {item.key: item for item in tracker.items(now, ops.run_work(Target(repo)).value, record, held=held)}


def rechecks(repo: Path) -> set[str]:
    return {item.address for item in ops.run_work(Target(repo)).value if item.status == Status.RECHECK}


def test_a_change_lists_the_rechecks_it_caused_and_no_recheck_is_a_task(repo: Path) -> None:
    fee_is_three(repo, built_rows=True)
    rows = rechecks(repo)
    assert rows
    found = wanted(repo)
    assert not rows & found.keys()  # no task of its own
    listed = {row.split("  ")[1] for row in parts_of(found[FEE].body.splitlines())["marks"] if row.startswith("recheck")}
    assert listed == rows & {str(m.address) for m in reach(snapshot_of(repo), snapshot_of(repo).resolve(FEE)).rechecks}  # type: ignore[arg-type]
    assert listed


def test_a_recheck_that_went_red_leaves_the_change_task_and_is_an_unbuilt_task_itself(repo: Path) -> None:
    fee_is_three(repo, built_rows=True)
    now = snapshot_of(repo)
    red = min(rechecks(repo))
    kept = {str(m.address) for m in caused(now, built.read_all(repo / KB), now.resolve(FEE))}  # type: ignore[arg-type]
    assert red in kept
    built.unstamp(repo / KB, now.entries[now.resolve(red)].path, red)  # type: ignore[index]
    #   # a red run deletes its line
    commit(repo, "red")
    found = wanted(repo)
    listed = [row for row in parts_of(found[FEE].body.splitlines()).get("marks", []) if red in row]
    assert not listed, listed
    assert red in found and found[red].title.startswith("unbuilt")


def test_a_task_held_for_a_recheck_closes_with_its_text_refreshed(repo: Path) -> None:
    fee_is_three(repo, built_rows=True)
    row = min(rechecks(repo))
    assert row not in wanted(repo)
    gone = wanted(repo, frozenset({row}))[row]
    assert not gone.owed and gone.title.startswith(row)


def test_a_recheck_whose_origin_is_cleared_is_not_listed_where_no_change_is(repo: Path) -> None:
    """Judgement call: only a change's task lists a recheck; a reader moved by its own test or an origin already cleared is in
    `ogy work` for a green run and in no task."""
    fee_is_three(repo, built_rows=True)
    now = snapshot_of(repo)
    path = now.entries[now.resolve(FEE)].path  # type: ignore[index]
    built.stamp(repo / KB, path, FEE, line(now, now.resolve(FEE)))  # type: ignore[arg-type]
    commit(repo, "fee cleared")
    assert rechecks(repo) and FEE not in wanted(repo)
    assert not (rechecks(repo) & wanted(repo).keys())
