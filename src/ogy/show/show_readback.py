"""Read-back of recorded answers, derived from sealed history events alone (no verb, no stored "already shown" position)."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import TYPE_CHECKING

from ogy.effective import postponement
from ogy.effective.assignments import answer_states
from ogy.events.speaker import display_name

if TYPE_CHECKING:
    from collections.abc import Callable

    from ogy.entries.model import Record
    from ogy.storage.snapshot import Snapshot


def option_name(snapshot: Snapshot, event: Record) -> str:
    """The reviewed option as it stood when it was chosen, named by its label when it has one."""
    option = snapshot.history.reviewed_option(event, snapshot.entries)
    label = option.text("label")
    return f"{option.text('id')} ({label})" if label else option.text("id")


def answer_lines(snapshot: Snapshot, key: str, event: Record, state_of: Callable[[str], str]) -> list[str]:
    state = state_of(key).replace("superseded", "not effective").replace("pending", postponement.postponed_words(event))
    choice = event.child("choice")
    lines = [
        f"{event.text('at')} {display_name(event)}: {postponement.chose(choice.text('decision'), option_name(snapshot, event))} [{state}]",
        f"  said: {event.text('said')}",
        f"  where: {event.text('where')}",
    ]
    if event.text("by") == "agent":
        lines.append(f"  delegated: {event.text('delegated')}")
    if event.text("note"):
        lines.append(f"  note: {event.text('note')}")
    if event.text("condition") == "pending" and state_of(key) != "pending":
        lines.append(f"  {postponement.postponed_words(event)} (superseded)")
    # An answer in a clash is settled from `ogy resolve`, which names it by who and when; its identity says nothing.
    return lines if state == "in a clash" else [*lines, f"  event: {key}"]


def current_day() -> date:
    return postponement.now().date()


def readback_view(snapshot: Snapshot, where: str | None = None, today: date | None = None) -> str:
    """The answers of one UTC day (`today`, else now) with paraphrase, speaker, delegation and note; `where` keeps one session's."""
    state_of = answer_states(snapshot)
    day = today or current_day()
    events = sorted(
        (
            (datetime.fromisoformat(event.text("at")), key, event)
            for key, event in snapshot.history.events.items()
            if event.text("operation") == "answer"
            and datetime.fromisoformat(event.text("at")).astimezone(UTC).date() == day
            and (where is None or event.text("where") == where)
        ),
        key=lambda row: row[:2],
    )
    noted = sum(1 for _, _, event in events if event.text("note"))
    lines = [f"Recorded today: {len(events)} answers, {noted} with a note"]
    for _, key, event in events:
        lines.extend(answer_lines(snapshot, key, event, state_of))
    return "\n".join(lines) + "\n"
