"""The computed agreement line: who agreed to a decision, derived from its answers alone."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.effective.assignments import effective_answers, given_as, pending_answers
from ogy.effective.postponement import postponed_words
from ogy.events.speaker import display_name

if TYPE_CHECKING:
    from ogy.storage.snapshot import Snapshot


def agreement_text(snapshot: Snapshot, address: str) -> str:
    """Who agreed (a name, else `owner`), with `(postponed until ...)`, an agent under its delegation, or nobody yet; never stored."""
    parts: list[str] = []
    for postponed, answers in ((False, effective_answers(snapshot)), (True, pending_answers(snapshot))):
        for answer in answers:
            if answer.decision != address:
                continue
            names: list[str] = []
            for key in given_as(snapshot, answer.id):
                event = snapshot.history.events.get(key)
                by = display_name(event) if event is not None else "unknown"
                grant = event.text("delegated") if event is not None and event.has("delegated") else ""
                names.append(
                    (f"agent under delegation {grant}" if by == "agent" and grant else by)
                    + (f" ({postponed_words(event)})" if postponed else "")
                )
            parts.extend(dict.fromkeys(names))  # one person who gave it twice is named once
    return ", ".join(parts) or "nobody yet (proposal only)"


def agreement_line(snapshot: Snapshot, address: str) -> str:
    return f"  Agreed by: {agreement_text(snapshot, address)}"


def subject_agreement(snapshot: Snapshot, subject: str) -> str:
    """` | agreed by: ...` for a subject inside a decision (`decision/x`, `decision/x#question`); empty for any other subject."""
    entry = snapshot.entries.get(subject.partition("#")[0])
    return (
        f" | agreed by: {agreement_text(snapshot, subject.partition('#')[0])}"
        if entry is not None and entry.text("kind") == "decision"
        else ""
    )
