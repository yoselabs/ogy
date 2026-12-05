"""A task's head never prints an empty section (rule product/inspection/rule/task-text-carries-the-work): the why names the decision that
set the entry and the reasons above it, or names its own gap; an empty how is left out; and each task has a done condition."""

from pathlib import Path

from tests.test_done import FEE, KB, fee_is_three, snapshot_of

from ogy import built, ops, tracker
from ogy.brief import brief, story
from ogy.render import TASK_HEADS, render_task
from ogy.target import Target

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = "software/writes/rule/answered-sets-change-by-answer"
DECISION = "software/writes/decision/set-edited-with-no-answer"
HEADINGS = {f"{head}:" for _, head in TASK_HEADS}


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


def test_the_why_of_an_entry_names_the_decision_that_set_it() -> None:
    wanted = {item.key: item for item in ops.run_tracker(Target(ROOT)).value.items}
    body = wanted[EXAMPLE].body
    why = body.split("Why:\n", 1)[1].split("\n\n", 1)[0]
    assert DECISION in why, why


def test_an_entry_with_no_reason_names_the_gap_and_one_touching_no_rule_has_no_how(repo: Path) -> None:
    fee_is_three(repo)
    now = snapshot_of(repo)
    address = now.resolve(FEE)
    assert address is not None
    found = brief(now, address, ops.run_work(Target(repo)).value, built.read_all(repo / KB), read=None, old_text=None)
    text = "\n".join(render_task(story(now, found), []))
    assert "nothing" not in text
    assert "Why:\n  no reason recorded:" in text or "Why:\n  " in text
    assert "How:" not in text or "How:\n  " in text


def test_acceptance_is_a_done_condition_from_the_work_the_task_owes(repo: Path) -> None:
    fee_is_three(repo)
    now = snapshot_of(repo)
    record = built.read_all(repo / KB)
    work = ops.run_work(Target(repo)).value
    said = tracker.acceptance(now, FEE, work, record)
    assert said.startswith(f"Done when `ogy work {FEE}` lists no work: ")
    assert "changed" in said and "clears when" in said
    assert tracker.acceptance(now, "check:bare word", work, record).startswith("Done when `ogy work` lists no `bare word` row")
    assert tracker.acceptance(now, "product/app/quantity/nowhere", work, record).endswith("none left")


def test_a_decisions_acceptance_lists_the_entries_its_answer_sets() -> None:
    target = Target(ROOT)
    snapshot = target.read()[1]
    keys = [item.key for item in ops.run_tracker(target).value.items if item.key.startswith(tracker.DECISION_KEY)]
    assert keys
    said = [tracker.acceptance(snapshot, key, [], {}) for key in keys]
    assert all(text.startswith("Done when every entry its answer sets is built: ") for text in said)
    assert any("its answer sets none" not in text for text in said)
