"""Answered decisions whose reason was since answered differently (decision reason-changed-is-work): computed, nothing stored."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from ogy.effective.candidates import reviewed_history

if TYPE_CHECKING:
    from ogy.entries.model import EffectiveAnswer, Record
    from ogy.storage.snapshot import Snapshot


@dataclass(frozen=True)
class ReasonChange:
    decision: str
    cited: str
    was: str
    now: str


@dataclass(frozen=True, order=True)
class Answered:
    at: datetime
    id: str
    option: str


def answered(snapshot: Snapshot) -> dict[str, list[Answered]]:
    """Each decision's unconditional answers, oldest first."""
    found: dict[str, list[Answered]] = {}
    for answer in reviewed_history(snapshot):
        event = snapshot.history.events.get(answer.id)
        if event is not None and answer.effective:
            record = Answered(datetime.fromisoformat(event.text("at")), answer.id, answer.option.text("id"))
            found.setdefault(answer.decision, []).append(record)
    return {decision: sorted(records) for decision, records in found.items()}


def reason_changes(snapshot: Snapshot, answers: tuple[EffectiveAnswer, ...]) -> list[ReasonChange]:
    """A decision cites a decision in `because`, and that one now holds another option than when the citer was last answered.

    One not yet answered at that time is compared with its first answer. Only direct citations count."""
    history = answered(snapshot)
    effective = {answer.id for answer in answers}
    current = {decision: [item for item in records if item.id in effective] for decision, records in history.items()}
    changes = []
    for decision, mine in sorted(current.items()):
        if not mine or decision not in snapshot.entries:
            continue
        since = mine[-1].at
        for reason in sorted(cited(snapshot.entries[decision]) - {decision}):
            theirs = current.get(reason)
            if not theirs:
                continue
            was = next((item for item in reversed(history[reason]) if item.at <= since), history[reason][0]).option
            if theirs[-1].option != was:
                changes.append(ReasonChange(decision, reason, was, theirs[-1].option))
    return changes


def cited(entry: Record) -> set[str]:
    """The entries an entry's `because` names, an option or a member counting as its entry."""
    return {reason.partition("#")[0] for reason in entry.strings("because")}
