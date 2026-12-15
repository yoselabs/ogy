"""Read-back of recorded answers, derived from sealed history events alone (no verb, no stored "already shown" position)."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ogy.v3.assignments import effective_answers, pending_answers

if TYPE_CHECKING:
    from ogy.v3.model import Record
    from ogy.v3.snapshot import Snapshot


def option_name(snapshot: Snapshot, event: Record) -> str:
    """The reviewed option as it stood when it was chosen, named by its label when it has one."""
    option = snapshot.history.reviewed_option(event, snapshot.entries)
    label = option.text("label")
    return f"{option.text('id')} ({label})" if label else option.text("id")


def answer_lines(snapshot: Snapshot, key: str, event: Record, effective: set[str], pending: set[str]) -> list[str]:
    state = "pending" if key in pending else "effective" if key in effective else "not effective"
    choice = event.child("choice")
    lines = [
        f"{event.text('at')} {event.text('by')}: {choice.text('decision')} -> {option_name(snapshot, event)} [{state}]",
        f"  said: {event.text('said')}",
        f"  where: {event.text('where')}",
    ]
    if event.text("by") == "agent":
        lines.append(f"  delegated: {event.text('delegated')}")
    if event.text("note"):
        lines.append(f"  note: {event.text('note')}")
    if event.text("condition") == "pending" and key not in pending:
        lines.append("  condition: pending (superseded)")
    return [*lines, f"  event: {key}"]


def readback_view(snapshot: Snapshot, where: str | None = None) -> str:
    """Every recorded answer with its paraphrase, speaker, delegation and note; `where` keeps one session's answers."""
    effective = {answer.id for answer in effective_answers(snapshot)}
    pending = {answer.id for answer in pending_answers(snapshot)}
    events = sorted(
        (
            (datetime.fromisoformat(event.text("at")), key, event)
            for key, event in snapshot.history.events.items()
            if event.text("operation") == "answer" and (where is None or event.text("where") == where)
        ),
        key=lambda row: row[:2],
    )
    noted = sum(1 for _, _, event in events if event.text("note"))
    agent = sum(1 for _, _, event in events if event.text("by") == "agent")
    lines = [f"Recorded: {len(events)} answers, {noted} with a note, {agent} by the agent"]
    for _, key, event in events:
        lines.extend(answer_lines(snapshot, key, event, effective, pending))
    return "\n".join(lines) + "\n"
