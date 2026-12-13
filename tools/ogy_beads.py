"""Sync the tracker from `ogy work --tracker` (decision software/cli/decision/work-to-tracker, answered ogy-writes-staged).

The runner outside ogy: ogy prints the tasks wanted (plain JSON: key, title, body, labels, owed, acceptance); this reads the tasks the
tracker holds through shelf's any-tracker (bd today), asks its pure `plan` what to write and applies the plan, every write fenced on the
state that was read. Which tracker is the adapter's business.

A task is keyed by the external ref the tracker holds (decision product/inspection/decision/task-identity): an entry's address, or
`check:<status>` for a text check. Its text opens with what it achieves, why, how and when, then the full brief (decision
product/inspection/decision/task-body, rule task-text-carries-the-work): printed by ogy, rewritten, title included, when the
fingerprint over title, text and acceptance differs. A task whose key left the work list closes (decision
product/inspection/decision/task-and-work-disagree, rule task-follows-its-work): when its entry still exists the text is refreshed
first, as the entry now stands, without statuses, proof or built rows (ogy returns it as an item that is not owed, asked for by
`--held`), and one claimed, in progress or written in gets a comment saying why; the task of a removed entry closes as it is.
A closed task whose work is still owed is an error naming the task and what is owed, never set back to work, never made again;
a person decides, and the rest of the plan is still written. A task named by an answered decision is keyed `decision:<address>`
(decision software/cli/decision/decision-items-close): the session that records the answer opens it, the sync never creates one,
rewrites it when the answer changes and closes it once a kind file cites the decision with `because`. Its text is the same head
ogy prints, then the line `SESSION_MARK` (ogy.tracker), then the text its session wrote, which is kept as written. The sync
reads, rewrites and closes only the tasks that carry its label (the enum member `ogy work --tracker` names, never a name written
here); every other task is left alone, except that an open task holding a `decision:` key without the label is an error, so it is
never silently unread. A key held twice and a task that carries the label and no key are errors too.

The log (decision product/inspection/decision/sync-log, rule sync-logs-its-changes): stdout gets the plan, then one `done` line per
task created, rewritten or closed and one `error` line per error, each with the task's id and the work item's key (a move is one
close and one create). No comment is written to log a change: a task's past text is the tracker's own history (`bd history <id>`).
The comment on a close is the one the rule above asks for. The exit code is 1 when any error was found.

The tracker is written only from main's tip (decision product/inspection/decision/tracker-written-from, answered main-tip; rule
product/inspection/rule/tracker-written-from-main): every worktree shares one bd database, so a write from a commit behind main
makes the tracker match an older knowledge base. `--apply` refuses, after printing the plan, unless HEAD and the commit `--rev`
reads are both the tip of the local branch `main` (the owner merges locally first; origin/main lags until pushed). A plan is shown anywhere.

Built here: decision product/inspection/decision/task-and-work-disagree.
Built here: decision product/inspection/decision/sync-log.

Usage: `just tasks [--rev HEAD] [--apply]`.
"""

import argparse
import json
import os
import sys
from dataclasses import replace
from pathlib import Path
from typing import TextIO

from any_tracker import ApplyError, Close, Held, Item, Plan, Policy, Reopen, Step, TrackerError, Warn, apply, line
from any_tracker import plan as plan_items
from any_tracker.beads import NO_BODY, BeadsTracker
from any_tracker.tracker import failed
from beads_client import Bd, Bead
from git_porcelain import RealRepo

from ogy import cli
from ogy.tracker import DECISION_KEY, SESSION_MARK
lazy from ogy.jsondoc import Json

KINDS = ("create", "rewrite", "close")  # nothing is ever set back to work: a closed task whose work is owed is an error


def _named(key: str) -> bool:
    return key.startswith(DECISION_KEY)


def session_text(description: str) -> str:
    """What the session that opened a decision's task wrote: what follows the mark when the sync has written its head already,
    else the whole text (a task as the session left it)."""
    text = description.split(SESSION_MARK, 1)[1] if SESSION_MARK in description else description
    return "" if text.strip() == NO_BODY else text.strip()


def shaped(wanted: list[Item], held: list[Held], texts: dict[str, Bead]) -> list[Item]:
    """The items as the sync may write them: a decision's task carries the head ogy prints and keeps the text its session wrote
    after the mark (task bodies are decision product/inspection/decision/task-body's). Work items are written as ogy prints them;
    any section a tracker's own rules add to a new task (bd's `## Acceptance Criteria`) is the adapter's."""
    by_key = {h.key: h for h in held if not h.closed}
    out = []
    for item in wanted:
        task = by_key.get(item.key) if _named(item.key) else None
        bead = texts.get(task.id) if task else None
        written = session_text(bead.description) if bead else ""
        out.append(replace(item, body=f"{item.body}\n\n{written}") if written else item)
    return out


TOUCHED_NOTE = "Closed by the sync: its work is done. The task was claimed or touched, so this says why."


def plan(wanted: list[Item], held: list[Held]) -> Plan:
    """What to write so the tasks match the wanted items: one task per key, its text current. The two key spaces are planned apart,
    because a task named by a decision is never created by the sync and never closed for being absent from the work list. A closed
    task whose work is owed is an error, whoever closed it (the plan would set one back to work that its own sync closed; decision
    product/inspection/decision/task-and-work-disagree says a person decides), and the error names what is owed."""
    work = plan_items([i for i in wanted if not _named(i.key)], [h for h in held if not _named(h.key)], Policy())
    decided = plan_items([i for i in wanted if _named(i.key)], [h for h in held if _named(h.key)], Policy(create=False, absent="leave"))
    owed = {i.key: i.title for i in wanted}
    steps: list[Step] = []
    for planned in (*work.steps, *decided.steps):
        step = Warn("closed_owed", planned.held.key, (planned.held.id,), "") if isinstance(planned, Reopen) else planned
        if isinstance(step, Warn) and step.kind == "closed_owed":
            what = f"({owed[step.key]}); " if step.key in owed else ""
            text = f"a closed task holds this key but its work is still owed {what}nothing is set back to work: a person decides"
            step = replace(step, text=text)
        if isinstance(step, Close) and step.held.touched and not step.comment:  # a done close (any-tracker leaves it uncommented)
            step = replace(step, comment=TOUCHED_NOTE)
        steps.append(step)
    return Plan(tuple(steps))


def read_items(repo: Path, rev: str, held: list[str] | None = None) -> tuple[str, list[Item]]:
    """The label of the sync's tasks and the wanted items, from `ogy work --tracker` at a commit; `held`: keys a task is held for
    whose work is gone, which come back as items that are not owed when their entry exists."""
    keys = [arg for key in held or [] for arg in ("--held", key)]
    code, lines = cli.run(["--repo", str(repo), "--rev", rev, "work", "--tracker", *keys])
    if code not in (cli.OK, cli.FINDINGS):
        msg = f"ogy work --tracker failed ({code}): " + " ".join(lines)
        raise SystemExit(msg)
    raw = json.loads("\n".join(lines))
    return raw["label"], [Item(i["key"], i["title"], i["body"], tuple(i["labels"]), i["owed"], i["acceptance"]) for i in raw["items"]]


def held_now(tracker: BeadsTracker, label: str) -> list[Held]:
    """The tasks as the tracker holds them."""
    return list(tracker.list(label))


def texts_of(bd: Bd, label: str) -> dict[str, Bead]:
    """The open tasks that carry the label, by id: what a decision's task holds as its text."""
    return {bead.id: bead for bead in bd.find(label=label)}


def unlabelled_decisions(bd: Bd, label: str) -> list[str]:
    """A line for each open task that holds a `decision:` key and carries no label: the sync does not read it, so it says so."""
    found = bd.call("list", "-n", "0", "--external-contains", DECISION_KEY, "--json")
    if found.code != 0:
        msg = f"bd list --external-contains: exit {found.code}: {(found.err or found.out).strip()}"
        raise failed(msg)
    rows: list[Json] = json.loads(found.out) if found.out.strip() else []
    return [
        f"{row['id']}: holds {row['external_ref']} but carries no label {label}, so the sync does not read it; add the label"
        for row in sorted(rows, key=lambda row: row["id"])
        if str(row.get("external_ref", "")).startswith(DECISION_KEY) and label not in row.get("labels", [])
    ]


def plan_now(bd: Bd, tracker: BeadsTracker, label: str, wanted: list[Item]) -> Plan:
    """The plan from the tracker as it is now."""
    held = held_now(tracker, label)
    return plan(shaped(wanted, held, texts_of(bd, label)), held)


def tip(repo: Path, ref: str) -> str:
    """The commit a ref names, or an empty string when the repository has no such ref."""
    done = RealRepo(repo, ambient=os.environ).try_run(repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    return done.out.strip() if done.rc == 0 else ""


def refusal(repo: Path, rev: str) -> str:
    """Why the tracker may not be written from this checkout, or an empty string when it may: decision
    product/inspection/decision/tracker-written-from (main-tip). HEAD and the commit read must both be local main's tip."""
    main_tip = tip(repo, "main")
    if not main_tip:
        return "refused: the repository has no local branch `main`, so there is no tip to write the tracker from."
    behind = [name for name, sha in (("HEAD", tip(repo, "HEAD")), (f"--rev {rev}", tip(repo, rev))) if sha != main_tip]
    if not behind:
        return ""
    return (
        f"refused: {' and '.join(behind)} is not the tip of main ({main_tip[:8]}). Every worktree shares one bd database, so a write "
        "from any other commit makes the tracker match an older knowledge base. Merge your knowledge base change into main, check "
        "out main's tip (the main checkout, or a detached worktree on it), and run `just tasks --apply` there. Nothing written."
    )


def _say(lines: list[str], stream: TextIO | None = None) -> None:
    for text in lines:
        (stream or sys.stdout).write(text + "\n")


def _error(warn: Warn) -> str:
    return "error" + line(warn)[len("warn") :]


def _plan_lines(steps: Plan) -> list[str]:
    """One line per write; before a close, the text the task is refreshed to (rule task-follows-its-work: the sync prints it)."""
    out: list[str] = []
    for step in steps.writes:
        out.append(line(step))
        if isinstance(step, Close):
            out += [f"  comment: {step.comment}"] if step.comment else []
            out += [f"  text | {text}" for text in step.refresh.body.splitlines()] if step.refresh else []
    return out


def write(bd: Bd, tracker: BeadsTracker, label: str, wanted: list[Item]) -> list[str]:
    """Read again (the fences must come from the state now) and apply the plan; a line for each write the tracker refused."""
    try:
        _say([f"done {done.line}" for done in apply(tracker, plan_now(bd, tracker, label, wanted))])
    except ApplyError as error:
        _say([f"done {done.line}" for done in error.done])
        return [f"error refused {line(step)}: {cause}" for step, cause in error.refusals]
    return []


def with_gone(repo: Path, rev: str, held: list[Held], wanted: list[Item]) -> list[Item]:
    """The wanted items, and the refreshed text of each open task whose work is gone while its entry stands."""
    named = {item.key for item in wanted}
    gone = sorted({h.key for h in held if h.key and not h.closed and not h.key.startswith((DECISION_KEY, "check:"))} - named)
    if not gone:
        return wanted
    _, more = read_items(repo, rev, gone)
    return [*wanted, *(item for item in more if not item.owed and item.key in gone)]


def sync(args: argparse.Namespace, bd: Bd) -> int:
    label, wanted = read_items(args.repo, args.rev)
    if not label:
        sys.stderr.write("the knowledge base names no task label (the enum product/inspection/enum/task-label): nothing to sync\n")
        return 1
    tracker = BeadsTracker(bd)
    wanted = with_gone(args.repo, args.rev, held_now(tracker, label), wanted)
    steps = plan_now(bd, tracker, label, wanted)
    problems = [f"error {text}" for text in unlabelled_decisions(bd, label)] + [_error(warn) for warn in steps.warnings]
    _say(_plan_lines(steps))
    counts = {kind: sum(1 for step in steps.writes if type(step).__name__.lower() == kind) for kind in KINDS}
    _say([", ".join([*(f"{counts[kind]} to {kind}" for kind in KINDS), f"{len(problems)} errors"])])
    if args.apply:
        if why := refusal(args.repo, args.rev):
            _say(problems)
            _say([why], sys.stderr)
            return 1
        problems += write(bd, tracker, label, wanted)
    _say(problems)
    if problems:
        _say([f"{len(problems)} error(s): a person decides, nothing is set back to work"], sys.stderr)
    return 1 if problems else 0


def parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ogy-tasks", description="Sync the tracker from ogy work --tracker; shows the plan unless --apply.", allow_abbrev=False
    )
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--rev", default="HEAD", help="the commit to read the work left from (default HEAD: what is committed)")
    parser.add_argument("--apply", action="store_true", help="make the changes in the tracker; without it nothing is written")
    parser.add_argument("--tracker-dir", type=Path, help="the folder whose bd to sync (default: the repository)")
    return parser


def main(argv: list[str] | None = None, bd: Bd | None = None) -> int:
    args = parser().parse_args(argv)
    bd = bd or Bd("ogy-beads", cwd=str(args.tracker_dir or args.repo), env=os.environ)  # find bd on the PATH of the shell that ran it
    try:
        return sync(args, bd)
    except TrackerError as error:
        sys.stderr.write(f"the tracker refused: {error}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
