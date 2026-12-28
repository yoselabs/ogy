from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from ogy.effective.assignments import pending_answers

if TYPE_CHECKING:
    from ogy.entries.model import Record
    from ogy.storage.snapshot import Snapshot

LIMIT = timedelta(days=2)
ACCEPTED = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}([T ]([01][0-9]|2[0-3]):[0-9]{2}(:[0-9]{2})?(Z|[+-][0-9]{2}(:?[0-9]{2})?)?)?")
NAME_A_DATE = "name a date or time to postpone to, at most two days ahead (a date means 00:00 UTC, as does a time without a zone)"


def now() -> datetime:
    return datetime.now(UTC)


def until_instant(value: object) -> str:
    text = value.strip() if isinstance(value, str) else ""
    try:
        named = datetime.fromisoformat(text) if ACCEPTED.fullmatch(text) else None
    except ValueError:
        named = None
    if named is None:
        message = f"not a date or time: {value!r}; {NAME_A_DATE}"
        raise ValueError(message)
    named = named if named.tzinfo else named.replace(tzinfo=UTC)
    current = now()
    if named <= current:
        message = f"{text} is not after now ({current.isoformat(timespec='minutes')}); {NAME_A_DATE}"
        raise ValueError(message)
    if named - current > LIMIT:
        message = f"{text} is more than two days after now ({current.isoformat(timespec='minutes')}); {NAME_A_DATE}"
        raise ValueError(message)
    return named.isoformat()


def chose(decision: str, option: str) -> str:
    return f"{decision} -> {option}" if option else decision


def postponed_words(event: Record | None) -> str:
    if event is None:
        return "postponed"
    leaning = "" if event.child("choice").text("option") else ", no option named"
    return f"postponed until {event.text('until')}{leaning}" if event.has("until") else f"postponed{leaning}"


@dataclass(frozen=True)
class Postponed:
    decision: str
    answer: str
    option: str
    until: str

    @property
    def due(self) -> bool:
        return not self.until or now() >= datetime.fromisoformat(self.until)


def postponements(snapshot: Snapshot) -> tuple[Postponed, ...]:
    found = []
    for answer in pending_answers(snapshot):
        event = snapshot.history.events.get(answer.id)
        until = event.text("until") if event is not None and event.has("until") else ""
        found.append(Postponed(answer.decision, answer.id, answer.option.text("id"), until))
    return tuple(found)


def not_yet_due(snapshot: Snapshot) -> frozenset[str]:
    return frozenset(item.decision for item in postponements(snapshot) if not item.due)
