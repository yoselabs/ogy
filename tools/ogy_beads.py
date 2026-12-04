"""Sync the tracker from `ogy work --tracker` (decision software/cli/decision/work-to-tracker, answered ogy-writes-staged).

The runner outside ogy: ogy prints the tasks wanted (plain JSON: key, title, body, labels, owed); this reads the tasks the tracker
holds through shelf's any-tracker (bd today), asks its pure `plan` what to write and applies the plan, every write fenced on the
state that was read. Which tracker is the adapter's business.

A task is keyed by the external ref the tracker holds (decision product/inspection/decision/task-identity): an entry's address, or
`check:<status>` for a text check. It is rewritten, title included, when the fingerprint over its title and body differs, and
closed when its key left the work list. A task named by an answered decision is keyed `decision:<address>` (decision
software/cli/decision/decision-items-close): the session that records the answer opens it, the sync never creates one, rewrites it
when the answer changes and closes it once a kind file cites the decision with `because`. The sync reads, rewrites and closes only
the tasks that carry its label (the enum member `ogy work --tracker` names, never a name written here); every other task is left
alone, except that an open task holding a `decision:` key without the label is printed and fails the run, so it is never silently
unread. A decision's task keeps the body its session wrote: the sync rewrites only its title (task bodies are decision
product/inspection/decision/task-body). A closed task whose work is still owed, a key held twice and a task that carries the label
and no key are printed and fail the run: a person decides; nothing is set back to work but a task this sync closed itself.

The first `--apply` adopts the open tasks the old runner keyed in bd metadata under their external ref (below); a plan
shows them as `adopt` lines and plans the rest as if they were adopted already.

The tracker is written only from main's tip (decision product/inspection/decision/tracker-written-from, answered main-tip; rule
product/inspection/rule/tracker-written-from-main): every worktree shares one bd database, so a write from a commit behind main
makes the tracker match an older knowledge base. `--apply` refuses, after printing the plan, unless HEAD and the commit `--rev`
reads are both the tip of the local branch `main` (the owner merges locally first; origin/main lags until pushed). A plan is shown anywhere.

Usage: `just tasks [--rev HEAD] [--apply]`.
"""

import argparse
import json
import os
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TextIO

from any_tracker import ApplyError, Held, Item, Plan, Policy, TrackerError, apply, line
from any_tracker import plan as plan_items
from any_tracker.beads import BeadsTracker
from any_tracker.tracker import failed
from beads_client import Bd, Bead
from git_porcelain import RealRepo

from ogy import cli
from ogy.tracker import DECISION_KEY
lazy from ogy.jsondoc import Json

# Adoption, the one-time step: adopt the open tasks the old runner keyed in bd metadata under their external ref.
#
# Decision product/inspection/decision/task-identity (answered external-ref): a task is keyed by the tracker's external ref, not by
# metadata. Until now `ogy_address` (a work item) or `ogy_decision` (an answered decision) in the metadata of a bead labelled
# `ogy-work` or `ogy-decision` held the key. Planning from the new key alone would close every such task and create it again, losing
# its claim and comments, so the runner adopts each open one first: it sets the external ref (the address, or `decision:<address>`),
# adds the label of the sync (decision product/inspection/decision/task-labelled), takes the old key out of the metadata and the old
# label off. Closed beads are not adopted: an item that comes back gets a new task, as before.
#
# The step is idempotent: its last write is taking the old label off, so a run that stopped halfway finds the bead again and writes
# the rest (the key is then read from the external ref). A bead that cannot be keyed, or whose external ref names another key, is
# reported and left as it is, never guessed. The legacy names below are the only place the old labels and metadata keys live.
LEGACY_WORK, LEGACY_DECISION = "ogy-work", "ogy-decision"
LEGACY_ADDRESS, LEGACY_FINGERPRINT = "ogy_address", "ogy_fingerprint"
LEGACY_DECIDED, LEGACY_OPTION = "ogy_decision", "ogy_option"
LEGACY_LABELS = (LEGACY_WORK, LEGACY_DECISION)
LEGACY_METADATA = (LEGACY_ADDRESS, LEGACY_FINGERPRINT, LEGACY_DECIDED, LEGACY_OPTION)


@dataclass(frozen=True)
class Adoption:
    id: str
    key: str
    legacy: str  # the old label to take off


def key_of(bead: Bead, legacy: str) -> str:
    """The key the old runner (or an interrupted adoption) gave a bead: from its metadata, else its external ref; "" when none."""
    name, prefix = (LEGACY_ADDRESS, "") if legacy == LEGACY_WORK else (LEGACY_DECIDED, DECISION_KEY)
    named = str(bead.metadata.get(name) or "")
    return f"{prefix}{named}" if named else bead.external_ref


def find(bd: Bd) -> tuple[list[Adoption], list[str]]:
    """What to adopt, and a line for each open bead that cannot be (no key, or an external ref naming another key)."""
    found: list[Adoption] = []
    refused: list[str] = []
    for legacy in LEGACY_LABELS:
        for bead in sorted(bd.find(label=legacy), key=lambda bead: bead.id):
            key = key_of(bead, legacy)
            if not key:
                refused.append(f"{bead.id}: labelled {legacy} but holds no key (its metadata write failed); not adopted, a person decides")
            elif bead.external_ref and bead.external_ref != key:
                refused.append(f"{bead.id}: its external ref {bead.external_ref!r} is not its key {key!r}; not adopted, a person decides")
            else:
                found.append(Adoption(bead.id, key, legacy))
    return found, refused


def _must(bd: Bd, *args: str) -> None:
    done = bd.call(*args)
    if done.code != 0:
        msg = f"bd {' '.join(args)}: exit {done.code}: {(done.err or done.out).strip()}"
        raise failed(msg)


def adopt(bd: Bd, adoptions: list[Adoption], label: str) -> None:
    """Write each adoption: external ref, label, old metadata off, old label off (last, so a stop halfway is found again)."""
    for one in adoptions:
        bead = bd.show(one.id)
        if bead is None:
            msg = f"{one.id} vanished while adopting it"
            raise failed(msg)
        if bead.external_ref != one.key:
            _must(bd, "update", one.id, "--external-ref", one.key)
        if label not in bead.labels:
            bd.add_label(one.id, label)
        if stale := [name for name in LEGACY_METADATA if name in bead.metadata]:
            bd.update(one.id, unset_metadata=stale)
        bd.remove_label(one.id, one.legacy)


KINDS = ("create", "rewrite", "reopen", "close")


def _named(key: str) -> bool:
    return key.startswith(DECISION_KEY)


def shaped(wanted: list[Item], held: list[Held], texts: dict[str, Bead]) -> list[Item]:
    """The items as the sync may write them: a decision's task keeps the body its session wrote and only its title follows the
    answer (task bodies are decision product/inspection/decision/task-body's). Work items are written as ogy prints them; any
    section a tracker's own rules add to a new task (bd's `## Acceptance Criteria`) is the adapter's."""
    by_key = {h.key: h for h in held if not h.closed}
    out = []
    for item in wanted:
        task = by_key.get(item.key) if _named(item.key) else None
        bead = texts.get(task.id) if task else None
        out.append(replace(item, body=bead.description) if bead else item)
    return out


def plan(wanted: list[Item], held: list[Held]) -> Plan:
    """What to write so the tasks match the wanted items: one task per key, its text current. The two key spaces are planned apart,
    because a task named by a decision is never created by the sync and never closed for being absent from the work list."""
    work = plan_items([i for i in wanted if not _named(i.key)], [h for h in held if not _named(h.key)], Policy())
    decided = plan_items([i for i in wanted if _named(i.key)], [h for h in held if _named(h.key)], Policy(create=False, absent="leave"))
    return Plan((*work.steps, *decided.steps))


def read_items(repo: Path, rev: str) -> tuple[str, list[Item]]:
    """The label of the sync's tasks and the wanted items, from `ogy work --tracker` at a commit."""
    code, lines = cli.run(["--repo", str(repo), "--rev", rev, "work", "--tracker"])
    if code not in (cli.OK, cli.FINDINGS):
        msg = f"ogy work --tracker failed ({code}): " + " ".join(lines)
        raise SystemExit(msg)
    raw = json.loads("\n".join(lines))
    return raw["label"], [Item(i["key"], i["title"], i["body"], tuple(i["labels"]), i["owed"]) for i in raw["items"]]


def held_now(tracker: BeadsTracker, label: str, adoptions: list[Adoption]) -> list[Held]:
    """The tasks as the tracker holds them, each task still to adopt read as already holding its key (so the plan before the
    adoption equals the plan after it)."""
    held = {task.id: task for task in tracker.list(label)}
    keys = {one.id: one.key for one in adoptions}
    for legacy in LEGACY_LABELS:
        for task in tracker.list(legacy):
            if task.id in keys and not task.closed:
                held[task.id] = replace(held.get(task.id, task), key=keys[task.id])
    return list(held.values())


def texts_of(bd: Bd, label: str) -> dict[str, Bead]:
    """The open tasks that carry the label or an old one, by id: what a decision's task holds as its text."""
    return {bead.id: bead for name in (label, *LEGACY_LABELS) for bead in bd.find(label=name)}


def unlabelled_decisions(bd: Bd, label: str) -> list[str]:
    """A line for each open task that holds a `decision:` key and carries no label: the sync does not read it, so it says so."""
    found = bd.call("list", "-n", "0", "--external-contains", DECISION_KEY, "--json")
    if found.code != 0:
        msg = f"bd list --external-contains: exit {found.code}: {(found.err or found.out).strip()}"
        raise failed(msg)
    rows: list[Json] = json.loads(found.out) if found.out.strip() else []
    named = (label, *LEGACY_LABELS)
    return [
        f"{row['id']}: holds {row['external_ref']} but carries no label {label}, so the sync does not read it; add the label"
        for row in sorted(rows, key=lambda row: row["id"])
        if str(row.get("external_ref", "")).startswith(DECISION_KEY) and not any(name in row.get("labels", []) for name in named)
    ]


def plan_now(bd: Bd, tracker: BeadsTracker, label: str, wanted: list[Item], adoptions: list[Adoption]) -> Plan:
    """The plan from the tracker as it is now."""
    held = held_now(tracker, label, adoptions)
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


def write(bd: Bd, tracker: BeadsTracker, label: str, wanted: list[Item], adoptions: list[Adoption]) -> list[str]:
    """Adopt, read again (the fences must come from the state now), and apply the plan; a line for each write the tracker refused."""
    adopt(bd, adoptions, label)
    try:
        _say([f"done {done.line}" for done in apply(tracker, plan_now(bd, tracker, label, wanted, []))])
    except ApplyError as error:
        _say([f"done {done.line}" for done in error.done])
        return [f"refused {line(step)}: {cause}" for step, cause in error.refusals]
    return []


def sync(args: argparse.Namespace, bd: Bd) -> int:
    label, wanted = read_items(args.repo, args.rev)
    if not label:
        sys.stderr.write("the knowledge base names no task label (the enum product/inspection/enum/task-label): nothing to sync\n")
        return 1
    tracker = BeadsTracker(bd)
    adoptions, unadoptable = find(bd)
    steps = plan_now(bd, tracker, label, wanted, adoptions)
    _say([f"adopt {one.id} {one.key}" for one in adoptions] + [line(step) for step in steps.writes])
    counts = {kind: sum(1 for step in steps.writes if type(step).__name__.lower() == kind) for kind in KINDS}
    _say([", ".join([f"{len(adoptions)} to adopt", *(f"{counts[kind]} to {kind}" for kind in KINDS)])])
    problems = [*unadoptable, *unlabelled_decisions(bd, label), *(line(warn) for warn in steps.warnings)]
    if args.apply:
        if why := refusal(args.repo, args.rev):
            _say([*problems, why], sys.stderr)
            return 1
        problems += write(bd, tracker, label, wanted, adoptions)
    _say(problems, sys.stderr)
    return 1 if problems else 0


def main(argv: list[str] | None = None, bd: Bd | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ogy-tasks", description="Sync the tracker from ogy work --tracker; shows the plan unless --apply."
    )
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--rev", default="HEAD", help="the commit to read the work left from (default HEAD: what is committed)")
    parser.add_argument("--apply", action="store_true", help="make the changes in the tracker; without it nothing is written")
    parser.add_argument("--tracker-dir", type=Path, help="the folder whose bd to sync (default: the repository)")
    args = parser.parse_args(argv)
    bd = bd or Bd("ogy-beads", cwd=str(args.tracker_dir or args.repo), env=os.environ)  # find bd on the PATH of the shell that ran it
    try:
        return sync(args, bd)
    except TrackerError as error:
        sys.stderr.write(f"the tracker refused: {error}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
