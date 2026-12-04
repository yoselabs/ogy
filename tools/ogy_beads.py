"""Sync bd from `ogy work --tracker` (decision software/cli/decision/work-to-tracker, answered print-and-runner).

The runner outside ogy: ogy prints the work left as items keyed by entry address; this reads them from a commit and the open
beads labelled `ogy-work`, and plans three things: create a bead for an item that has none, rewrite a bead whose fingerprint
differs from the item's, close a bead whose address the work left no longer lists. A bead without the label is never touched.
It shows the plan and changes nothing unless `--apply` is given. A closed bead is not reopened: an item that comes back gets a
new bead (Fable's recommendation; the owner has not decided it).

Beads labelled `ogy-decision` hold an answer whose work lives in a kind file, so no work item lists it (decision
software/cli/decision/decision-items-close, answered computed-close). Their metadata names the decision (`ogy_decision`) and the
option it was filed for (`ogy_option`). One closes when a kind file or field cites its decision with `because`; one is rewritten
when the decision's answer in force is another option. The session that records the answer opens it.

The tracker is written only from main's tip (decision product/inspection/decision/tracker-written-from, answered main-tip; rule
product/inspection/rule/tracker-written-from-main): every worktree shares one bd database, so a write from a commit behind main
makes the tracker match an older knowledge base. `--apply` refuses, after printing the plan, unless HEAD and the commit `--rev`
reads are both the tip of the local branch `main` (the owner merges locally first; origin/main lags until pushed). A plan is shown anywhere.

Usage: `just beads [--rev HEAD] [--apply]`.
"""

import argparse
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from beads_client import Bd, Bead, NewBead
from git_porcelain import RealRepo

from ogy import cli
from ogy import config as settings
from ogy.brief import sentence
from ogy.kindreasons import cited
from ogy.ontology import DEFAULT_ONTOLOGY
from ogy.settle import decisions
from ogy.target import Target

LABEL = "ogy-work"
ADDRESS, FINGERPRINT = "ogy_address", "ogy_fingerprint"
DECIDED = "ogy-decision"
DECISION, OPTION = "ogy_decision", "ogy_option"

type Kind = Literal["create", "rewrite", "close"]


@dataclass(frozen=True)
class Item:
    key: str
    title: str
    fingerprint: str
    brief: str


@dataclass(frozen=True)
class Action:
    kind: Kind
    key: str
    bead: str = ""  # the bead to rewrite or close
    item: Item | None = None
    answer: Answer | None = None  # for an ogy-decision bead: the answer in force it is rewritten to
    reason: str = ""  # why a bead closes, when not that the work left no longer lists it


@dataclass(frozen=True)
class Answer:
    """The answer in force of a decision: the option chosen and its label."""

    option: str
    label: str


def plan(items: list[Item], beads: list[Bead]) -> list[Action]:
    """What to do so the open ogy beads match the work left: one bead per item, its fingerprint current."""
    held = {str(bead.metadata.get(ADDRESS)): bead for bead in beads if LABEL in bead.labels and bead.metadata.get(ADDRESS)}
    actions: list[Action] = []
    for item in items:
        bead = held.get(item.key)
        if bead is None:
            actions.append(Action("create", item.key, item=item))
        elif str(bead.metadata.get(FINGERPRINT, "")) != item.fingerprint:
            actions.append(Action("rewrite", item.key, bead.id, item))
    keys = {item.key for item in items}
    actions += [Action("close", key, bead.id) for key, bead in sorted(held.items()) if key not in keys]
    # A labelled bead with no address (its metadata write failed after the create) would be duplicated forever: close it.
    lost = [bead for bead in beads if LABEL in bead.labels and not bead.metadata.get(ADDRESS)]
    actions += [Action("close", "", bead.id) for bead in sorted(lost, key=lambda bead: bead.id)]
    return actions


def plan_decided(beads: list[Bead], cited: set[str], answers: dict[str, Answer]) -> list[Action]:
    """For the open beads labelled ogy-decision: close one whose decision a kind file cites; rewrite one whose decision is now
    answered with another option than the one it was filed for (or that records none yet)."""
    actions: list[Action] = []
    for bead in sorted(beads, key=lambda bead: bead.id):
        decision = str(bead.metadata.get(DECISION, ""))
        if DECIDED not in bead.labels or not decision:
            continue
        if decision in cited:
            actions.append(Action("close", decision, bead.id, reason=f"a kind file cites {decision} with because"))
        elif (answer := answers.get(decision)) is not None and str(bead.metadata.get(OPTION, "")) != answer.option:
            actions.append(Action("rewrite", decision, bead.id, answer=answer))
    return actions


def apply(actions: list[Action], bd: Bd) -> None:
    for action in actions:
        item = action.item
        if action.answer is not None:  # an ogy-decision bead: its decision is answered with another option
            label = f"Answered decision {action.key} (option {action.answer.option}): {action.answer.label}"
            bd.update(action.bead, description=label, metadata={DECISION: action.key, OPTION: action.answer.option})
            continue
        if action.kind == "close":
            why = action.reason or (
                f"ogy work no longer lists {action.key}: built or removed" if action.key else "an ogy-work bead with no address"
            )
            bd.close(action.bead, why)
            continue
        if item is None:
            continue
        meta = {ADDRESS: item.key, FINGERPRINT: item.fingerprint}
        if action.kind == "create":
            done = f"ogy work no longer lists {item.key}"
            made = bd.create(NewBead(item.title, description=item.brief, acceptance_criteria=done, labels=(LABEL,)))
            bd.update(made, metadata=meta)
        else:
            bd.update(action.bead, description=item.brief, metadata=meta)


def read_items(repo: Path, rev: str) -> list[Item]:
    _, lines = cli.run(["--repo", str(repo), "--rev", rev, "work", "--tracker"])
    return [Item(raw["key"], raw["title"], raw["fingerprint"], raw["brief"]) for raw in json.loads("\n".join(lines))]


def read_decided(repo: Path, rev: str) -> tuple[set[str], dict[str, Answer]]:
    """What the kind files cite with `because`, and each decision's answer in force, read from the commit."""
    target = Target(repo, rev=rev, ontology=settings.read(repo).ontology or DEFAULT_ONTOLOGY)
    _, snapshot = target.read()
    answers: dict[str, Answer] = {}
    for decision in decisions(snapshot):
        force = decision.in_force
        if force is not None and force.by_answer:
            option = snapshot.resolve(f"{decision.address}/{decision.names.option}/{force.option}")
            answers[str(decision.address)] = Answer(force.option, sentence(snapshot, option) if option else "")
    return cited(target.kinds()), answers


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
        "out main's tip (the main checkout, or a detached worktree on it), and run `just beads --apply` there. Nothing written."
    )


def main(argv: list[str] | None = None, bd: Bd | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ogy-beads", description="Sync bd from ogy work --tracker; shows the plan unless --apply.")
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--rev", default="HEAD", help="the commit to read the work left from (default HEAD: what is committed)")
    parser.add_argument("--apply", action="store_true", help="make the changes in bd; without it nothing is written")
    parser.add_argument("--tracker-dir", type=Path, help="the folder whose bd to sync (default: the repository)")
    args = parser.parse_args(argv)
    where = str(args.tracker_dir or args.repo)
    bd = bd or Bd("ogy-beads", cwd=where, env=os.environ)  # find bd on the PATH of the shell that ran it
    cited, answers = read_decided(args.repo, args.rev)
    actions = plan(read_items(args.repo, args.rev), bd.find(label=LABEL)) + plan_decided(bd.find(label=DECIDED), cited, answers)
    counts = {kind: sum(1 for action in actions if action.kind == kind) for kind in ("create", "rewrite", "close")}
    for action in actions:
        sys.stdout.write(f"{action.kind} {action.bead or '-'} {action.key}\n")
    sys.stdout.write(f"{counts['create']} to create, {counts['rewrite']} to rewrite, {counts['close']} to close\n")
    if args.apply:
        if why := refusal(args.repo, args.rev):
            sys.stderr.write(why + "\n")
            return 1
        apply(actions, bd)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
