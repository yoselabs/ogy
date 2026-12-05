"""A task's head never prints an empty section (rule product/inspection/rule/task-text-carries-the-work): the why names every decision
that set the entry and the reasons above it, or names its own gap; an empty how is left out; and each task has a done condition that
agrees with whether the task is owed."""

import json
from collections.abc import Callable, Mapping
from pathlib import Path

import pytest
from any_tracker import Item
from tests.conftest import Kb
from tests.test_done import FEE, KB, fee_is_three, snapshot_of

from ogy import built, cli, ops, tracker
from ogy.brief import brief, story
from ogy.briefchange import CLEARS_REMOVED
from ogy.receipts import Status, Work
from ogy.render import TASK_HEADS, render_task
from ogy.target import Target

type Make = Callable[[Mapping[str, str | None] | None], Kb]

ROOT = Path(__file__).resolve().parents[1]
HEADINGS = {f"{head}:" for _, head in TASK_HEADS}
ACTOR = "product/app/actor/member"
ANSWERED = "answers: [{chose: a, said: Yes, at: '2026-11-12T10:05:00+01:00', where: 'ai:claude/1'}]\n"


def decides(says: str) -> str:
    sets = f"{{{ACTOR}: {{says: {says}}}}}"
    return f"question: Who is a member?\noptions:\n  a: {{label: A, sets: {sets}}}\nproposal: {{chose: a, why: x}}\n{ANSWERED}"


def head_of(made: Kb, text: str) -> list[str]:
    now = made.snapshot
    address = now.resolve(text)
    assert address is not None
    return render_task(story(now, brief(now, address, [], {}, read=None, old_text=None)), [])


def test_no_task_of_the_real_knowledge_base_prints_nothing_or_an_empty_section() -> None:
    wanted = ops.run_tracker(Target(ROOT)).value
    assert wanted.items
    for item in wanted.items:
        lines = item.body.splitlines()
        for at, text in enumerate(lines):
            if text in HEADINGS or (text.endswith(":") and not text.startswith(" ")):
                after = lines[at + 1] if at + 1 < len(lines) else ""
                assert after.strip(), (item.key, text, "an empty section")
                assert after != "  nothing", (item.key, text)


def test_every_decision_that_sets_an_entry_is_in_its_why_and_when(kb: Make) -> None:
    made = kb({"product/app/decision/who-first.yml": decides("A person."), "product/app/decision/who-second.yml": decides("A human.")})
    head = head_of(made, ACTOR)
    why = head[head.index("Why:") : head.index("When:")]
    for name in ("who-first", "who-second"):
        address = f"product/app/decision/{name}"
        assert any(address in line for line in why), (name, why)
        assert any(address in line for line in head[head.index("When:") :]), (name, head)


def test_a_direct_reason_is_never_cut_by_the_cap(kb: Make) -> None:
    many = {f"product/app/decision/d{n}.yml": decides(f"S{n}.") for n in range(8)}
    head = head_of(kb(many), "product/app/workflow/sign-in")
    assert any("product/app/decision/sign-in " in line for line in head[head.index("Why:") :]), head


def test_an_entry_with_no_reason_says_so_exactly_and_has_no_how_section(kb: Make) -> None:
    made = kb({"product/app/actors.yml": "- {id: member, says: A person., nature: human}\n- {id: lone, says: Alone., nature: human}\n"})
    lone = made.snapshot.resolve("product/app/actor/lone")
    assert lone is not None
    found = story(made.snapshot, brief(made.snapshot, lone, [], {}, read=None, old_text=None))
    gaps = [row for row in found if row[0] == "why"]
    assert gaps == [("why", "", "", "no reason recorded: product/app/actor/lone has no `because` or parent link")]
    head = render_task(found, [])
    assert "How:" not in head
    assert "nothing" not in "\n".join(head)


def test_every_item_of_the_real_knowledge_base_is_owed_exactly_when_its_acceptance_is_open() -> None:
    """An owed task never says a met condition and a done one lists no open row: both read the same rows."""
    target = Target(ROOT)
    wanted = ops.run_tracker(target).value.items
    said = {item.key: item.acceptance for item in wanted}
    assert wanted
    rows: dict[str, list[Work]] = {}
    for row in ops.run_work(target).value:
        if str(row.status) not in tracker.TEXT_CHECKS and row.status != Status.RECHECK:
            rows.setdefault(row.address, []).append(row)
    assert all(item.key in rows for item in wanted if item.owed and "/" in item.key and not item.key.startswith(tracker.DECISION_KEY))
    kinds = {"entry": 0, "decision": 0, "check": 0}
    for item in wanted:
        text = said[item.key]
        assert text.strip(), item.key
        kind = "decision" if item.key.startswith(tracker.DECISION_KEY) else "check" if item.key.startswith("check:") else "entry"
        kinds[kind] += 1
        if item.owed:
            assert text.startswith("Done when "), (item.key, text)
            if kind == "entry":  # every row the task owns is in its condition
                assert all(str(row.status) in text for row in rows.get(item.key, [])), (item.key, text)
        else:
            assert text.startswith("Done: "), (item.key, text)
    assert kinds["decision"] and kinds["entry"], kinds


def test_acceptance_of_an_entry_lists_exactly_the_rows_it_owns_and_dedupes_what_clears(repo: Path) -> None:
    fee_is_three(repo)
    now, record = snapshot_of(repo), built.read_all(repo / KB)
    work = ops.run_work(Target(repo)).value
    owned = [row for row in work if row.address == FEE]
    texts = [*work, Work(FEE, "number in text", "", None, "says holds 5 ms"), Work(FEE, str(Status.RECHECK), "", None, "reads it")]
    said = tracker.acceptance(now, FEE, texts, record)
    assert said.startswith(f"Done when `ogy work {FEE}` lists no work: ")
    assert "number in text" not in said and "recheck" not in said  # the rows of other tasks
    assert all(str(row.status) in said for row in owned)
    parts = said.split(": ", 1)[1].split("; ")
    assert len(parts) == len(set(parts))
    wanted = {item.key: item for item in tracker.items(now, texts, record)}
    assert wanted[FEE].owed
    assert tracker.acceptance(now, FEE, [], record) == f"Done: `ogy work {FEE}` lists no work."


def test_acceptance_of_a_check_is_its_real_rows_and_of_a_removed_entry_says_nothing_clears_it(repo: Path) -> None:
    now, record = snapshot_of(repo), {}
    rows = [Work(FEE, "number in text", "", None, "says holds 5 ms"), Work("product/app/quantity/gone", "removed", "", None, "the ledger")]
    found = {item.key: item for item in tracker.items(now, rows, record)}
    check = tracker.acceptance(now, "check:number in text", rows, record)
    assert check == f"Done when `ogy work` lists no `number in text` row: {FEE}: says holds 5 ms" and "check:number in text" in found
    removed = tracker.acceptance(now, "product/app/quantity/gone", rows, record)
    assert removed.endswith(CLEARS_REMOVED) and "removed: the ledger" in removed
    assert tracker.acceptance(now, "check:number in text", [], record) == "Done: `ogy work` lists no `number in text` row."


def test_acceptance_of_a_decision_is_that_a_kind_file_cites_it(kb: Make) -> None:
    now = kb({}).snapshot
    key = "product/app/decision/sign-in"
    said = tracker.acceptance(now, f"decision:{key}", [], {})
    assert said.startswith(f"Done when a kind file cites {key} as `because`")
    assert tracker.acceptance(now, f"decision:{key}", [], {}, frozenset({key})).startswith("Done: a kind file cites")
    owed = {item.key: item.owed for item in tracker.items(now, [], {}, frozenset({key}))}
    assert owed[f"decision:{key}"] is False


def test_a_done_key_has_its_acceptance(repo: Path) -> None:
    now, record = snapshot_of(repo), {}
    found = {item.key: item for item in tracker.items(now, [], record, held=frozenset({FEE}))}
    assert found[FEE].owed is False
    assert found[FEE].acceptance == f"Done: `ogy work {FEE}` lists no work."


@pytest.mark.parametrize("key", ["", "x"])
def test_an_unknown_key_reads_as_done_not_as_an_open_condition(repo: Path, key: str) -> None:
    assert tracker.acceptance(snapshot_of(repo), key, [], {}).startswith("Done: ")


def test_the_tracker_json_carries_an_acceptance_that_any_tracker_accepts_for_the_whole_real_knowledge_base() -> None:
    """`tools/ogy_beads.py` builds an any_tracker Item from each JSON item, which raises for a titled item with no acceptance."""
    code, lines = cli.run(["--repo", str(ROOT), "work", "--tracker"])
    assert code in (cli.OK, cli.FINDINGS)
    raw = json.loads("\n".join(lines))["items"]
    assert raw
    built_items = [Item(i["key"], i["title"], i["body"], tuple(i["labels"]), i["owed"], i["acceptance"]) for i in raw]
    assert all(item.acceptance.strip() for item in built_items)
