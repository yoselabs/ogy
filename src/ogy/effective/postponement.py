"""Postponed cards: the date a postponement names, and whether it has come. Only the date is stored; `now` is read when reading."""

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
# A date, or a date with a time and an optional zone; `fromisoformat` alone also takes basic, week and 24:00 forms.
ACCEPTED = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}([T ]([01][0-9]|2[0-3]):[0-9]{2}(:[0-9]{2})?(Z|[+-][0-9]{2}(:?[0-9]{2})?)?)?")
NAME_A_DATE = "name a date or time to postpone to, at most two days ahead (a date means 00:00 UTC, as does a time without a zone)"


def now() -> datetime:
    """The one clock: tests replace it."""
    return datetime.now(UTC)


def until_instant(value: object) -> str:
    """The stored form of the date or time a postponement names: after now, at most two days ahead, with its offset."""
    text = value.strip() if isinstance(value, str) else ""
    try:
        named = datetime.fromisoformat(text) if ACCEPTED.fullmatch(text) else None
    except ValueError:  # the right shape and no such day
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
    """`decision -> option`; a postponement that named no option leans to none, so only the decision."""
    return f"{decision} -> {option}" if option else decision


def postponed_words(event: Record | None) -> str:
    """How every view words an answer stored as `pending`; one recorded without a date names none."""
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
        """An answer recorded without a date (before postponements named one) is due at once."""
        return not self.until or now() >= datetime.fromisoformat(self.until)


def postponements(snapshot: Snapshot) -> tuple[Postponed, ...]:
    """Every postponement no later answer has closed."""
    found = []
    for answer in pending_answers(snapshot):
        event = snapshot.history.events.get(answer.id)
        until = event.text("until") if event is not None and event.has("until") else ""
        found.append(Postponed(answer.decision, answer.id, answer.option.text("id"), until))
    return tuple(found)


def not_yet_due(snapshot: Snapshot) -> frozenset[str]:
    """The decisions nobody is asked about until their date comes."""
    return frozenset(item.decision for item in postponements(snapshot) if not item.due)
