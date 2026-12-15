"""The start of a changed item's brief and the edges of done (decisions software/cli/decision/work-brief, answered
brief-leads-with-the-change, and software/ontology/decision/done-is-rolled-up, answered computed-over-lines)."""

import json
from dataclasses import replace
lazy from pathlib import Path

from tests.conftest import commit
from tests.test_done import GOAL, KB, PAGE, SRC, WF, at, fee_is_three, line, lines, parts_of, snapshot_of
from tests.test_writes import w
from tests.v1_fixtures import ogy
lazy import pytest

from ogy import brief, briefchange, built, cli, ops, tracker
from ogy.done import Standing
from ogy.receipts import Status, Work
from ogy.target import Target

FEE = "product/app/quantity/fee"


def test_a_changed_fields_brief_prints_the_old_text_found_in_history_and_says_when_it_is_not_found(repo: Path) -> None:
    fee_is_three(repo)
    row = parts_of(ogy(repo, "work", FEE)[1])["change"][0]
    assert "was: 2" in row and "now: 3" in row, row
    path = repo / KB / "built/product/app/quantities.yml"
    path.write_text(path.read_text().replace(built.read_all(repo / KB)[FEE].own["is"], "deadbeefcafe"))
    commit(repo, "a hash no commit ever had")
    again = parts_of(ogy(repo, "work", FEE)[1])["change"]
    assert any("old text not found" in text for text in again), again


def test_no_task_brief_holds_a_text_check_or_a_recheck_row(repo: Path) -> None:
    """Decisions text-rows-grouped and recheck-is-a-task: a task's text lists neither."""
    fee_is_three(repo, built_rows=True)
    work = [*ops.run_work(Target(repo)).value, Work(FEE, "number in text", "", None, "says holds 5 ms")]
    statuses = {str(item.status) for item in work}
    assert "recheck" in statuses and statuses & tracker.TEXT_CHECKS
    found = tracker.items(snapshot_of(repo), work, built.read_all(repo / KB))
    assert found
    banned = {*tracker.TEXT_CHECKS, "recheck"}
    for item in found:
        if not item.key.startswith("check:"):
            rows = parts_of(item.body.splitlines()).get("work", [])
            assert not any(row.split("  ")[0] in banned for row in rows), item.key


def test_a_reason_nothing_follows_is_open_on_its_own_line(repo: Path) -> None:
    code, said = w(repo, "put", json.dumps([{"address": GOAL, "says": "Neighbours share.", "src": [SRC]}]))
    assert code == cli.OK, said
    commit(repo, "lone goal")
    now = snapshot_of(repo)
    found = Standing(now, lines(now, GOAL), []).of(at(now, GOAL))
    assert not found.done and "nothing tracked follows it" in found.open[0][1]


def test_every_status_that_opens_a_brief_says_what_clears_it_and_a_carried_entry_is_told_a_statement(repo: Path) -> None:
    now = snapshot_of(repo)
    assert frozenset(briefchange.CLEARS) == briefchange.LEADS
    for status in briefchange.LEADS:
        assert briefchange.clears(now, at(now, WF), status, []).strip()
    assert "statement only" in briefchange.clears(now, at(now, WF), Status.CHANGED, [])  # a workflow is carried
    assert "statement only" not in briefchange.clears(now, at(now, PAGE), Status.CHANGED, [])  # an interface has a test of its own
    assert "once the entry it reads" in briefchange.clears(now, at(now, WF), Status.RECHECK, ["input.x"])


def test_a_changed_item_with_a_place_says_where_it_is_built(repo: Path) -> None:
    path = repo / KB / "product/app/interface/page.yml"
    path.write_text(path.read_text() + "proof: ['code:app.py#lend']\n")
    commit(repo, "page has a place")
    now = snapshot_of(repo)
    page = at(now, PAGE)
    built.stamp(repo / KB, now.entries[page].path, PAGE, replace(line(now, page), own={"says": "an older hash"}))
    commit(repo, "page line")
    assert any("code:app.py#lend" in row for row in parts_of(ogy(repo, "work", PAGE)[1])["built at"])


def test_the_open_parts_cut_from_a_brief_are_counted(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(brief, "MAX_OPEN", 1)
    now = snapshot_of(repo)
    found = brief.brief(now, at(now, WF), [], {}, read=None, old_text=None)
    assert found.done is not None and len(found.done.open) > 1
    said = [row[3] for row in brief.rows(now, found, {}) if row[0] == "done"]
    assert f"and {len(found.done.open) - 1} more not current" in said


def test_a_pain_only_decisions_follow_is_open_and_a_carried_entrys_code_change_is_cleared_by_a_statement(repo: Path) -> None:
    pain = "product/app/pain/idle"
    records = [{"address": pain, "says": "Tools sit idle."}, {"address": GOAL, "says": "Share.", "src": [SRC], "because": [pain]}]
    code, said = w(repo, "put", json.dumps(records))
    assert code == cli.OK, said
    commit(repo, "a pain a goal cites")
    now = snapshot_of(repo)
    found = Standing(now, {**lines(now, pain), **lines(now, GOAL)}, []).of(at(now, pain))
    assert not found.done and "nothing tracked follows it" in found.open[0][1]
    for status in (Status.CODE_CHANGED, Status.DOC_CHANGED):
        carried = briefchange.clears(now, at(now, WF), status, [])
        assert "green run" not in carried and ("statement only" in carried or "--confirm" in carried)
        assert "green run" in briefchange.clears(now, at(now, PAGE), status, []) or "--confirm" in briefchange.clears(
            now, at(now, PAGE), status, []
        )
