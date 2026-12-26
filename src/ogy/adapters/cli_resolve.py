"""One resolve verb: the owner's choice of line for a forked target."""

from __future__ import annotations

from functools import partial
from typing import Annotated, Literal
lazy from pathlib import Path

import verbs
from pydantic import Field
from verb_cli import POSITIONAL

from ogy.adapters.command_output import Out, print_findings
from ogy.adapters.refusals import UsageRefusedError
from ogy.adapters.verb_run import execute, locate
from ogy.effective.assignments import effective_answers
from ogy.events import speaker
from ogy.events.history_chain import ancestry
from ogy.events.history_losses import rewritten, set_aside_changes
from ogy.events.set_aside import order
from ogy.write.resolve import resolve_fork
lazy from ogy.storage.snapshot import Snapshot
lazy from ogy.storage.storage import StorageBaseline

__all__ = ["NAME", "Resolve"]

NAME = "resolve"


def resolve(out: Out, snapshot: Snapshot, directory: Path, *, target: str, keep: str, seen: str, said: str, where: str, by: str) -> int:
    result = resolve_fork(directory, target, keep, seen, said=said, where=where, by=by, repository=snapshot.repository)
    if not result.can_save:
        # Every refusal here is the person's to settle: the text says how, so no policy line for an agent follows it.
        for finding in result.findings:
            out.write(f"{finding.text}\n")
        return 3
    print_findings(result.findings, out)
    out.write(f"resolved {target}: kept the line of {keep}; the other line stays stored and uncounted\n")
    if result.snapshot is not None:
        for line in report(snapshot, result.snapshot):
            out.write(f"{line}\n")
    return 0


def report(before: Snapshot, after: Snapshot) -> list[str]:
    """What this resolve set aside: each answer, each value that went back, and the cards left open."""
    history = after.history
    fresh = [event for key, event in history.events.items() if key not in before.history.events]
    event = next(item for item in fresh if item.text("operation") == "resolve")
    discarded = event.child("resolve").strings("discarded")
    # Overturning a settlement also drops what that settlement had kept.
    parents = order(history.events)
    overturned = [key for key in discarded if history.events[key].text("operation") == "resolve"]
    for key in overturned:
        line = ancestry(parents, history.events[key].child("resolve").text("keep"))
        earlier = [history.events[name] for name in ancestry(parents, key) if history.events[name].text("operation") == "resolve"]
        gone = {name for item in earlier for name in item.child("resolve").strings("discarded")}
        discarded += tuple(sorted((line & history.set_aside) - gone - set(discarded)))
    answers = [history.events[key] for key in discarded if history.events[key].text("operation") == "answer"]
    lines = [f"overturned: the earlier settlement {key} ({history.events[key].text('said')})" for key in overturned]
    lines += [
        f"set aside: the answer {item.child('choice').text('option')} to {item.child('choice').text('decision')} ({item.text('said')})"
        for item in answers
    ]
    kept = {name: str(ref) for name, ref in event.child("after").data.items()}
    version = partial(history.resolve, entries=after.entries)
    undone = set_aside_changes(history.events, discarded, kept, version)
    lines += [f"went back: {change.words()} is undone" for change in undone]
    # The file may have held what Git picked from events this resolve does not itself discard: every other field it changed.
    named = {(change.target, change.path) for change in undone}
    lines += [
        f"changed in the file: {change.words()}"
        for change in rewritten(before.entries, after.entries, sorted(kept))
        if (change.target, change.path) not in named
    ]
    cards = {item.child("choice").text("decision") for item in answers}
    if reopened := sorted(cards - {answer.decision for answer in effective_answers(after)}):
        lines.append(f"open again, the only answer was set aside: {', '.join(reopened)}")
    return lines


class Resolve:
    @verbs.write(destructive=True, idempotent=False, open_world=False)
    def resolve(
        self,
        directory: Annotated[Path, POSITIONAL, Field(description="the directory of entries to resolve in")],
        target: Annotated[str, POSITIONAL, Field(description="the forked entry address, as check or review printed it")],
        *,
        keep: Annotated[str, Field(description="the event whose line stays: one competing tip of the fork")],
        seen: Annotated[
            str, Field(description="the fork fingerprint check or review printed as `seen`; a fork that grew since is refused")
        ],
        said: Annotated[str, Field(description="the owner's choice in one plain line")],
        where: Annotated[str, Field(description="session identity, or explicit unknown")] = "unknown",
        by: Annotated[Literal["owner", "agent"] | None, Field(description="only the owner resolves: pass owner")] = None,
    ) -> verbs.Outcome:
        """Keep one line of a history fork (every connected entry settles together); the other stays stored but uncounted."""
        shared = verbs.shared()
        if (shared.rev or ".") != ".":
            message = "only the working copy can be resolved"
            raise UsageRefusedError(message)
        where_to = locate(shared, directory)

        def run(out: Out, snapshot: Snapshot, baseline: StorageBaseline | None) -> int:
            del baseline
            return resolve(out, snapshot, where_to, target=target, keep=keep, seen=seen, said=said, where=where, by=speaker.resolve(by))

        return execute(shared, where_to, run)
