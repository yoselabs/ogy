"""The words for what an answer asks again, the same in the preview, after `answer` and in bare `review`: the question and the
option's label first, the address in brackets, for an owner who does not read ids."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from ogy.check.readiness import exact

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from ogy.check.reason_changes import ReasonChange
    from ogy.storage.snapshot import Snapshot

NOT_CHECKED = "Not checked: what depends on this only in its wording. Search: ogy find <words>"
PENDING_PREVIEW = "With --pending, none of this applies yet."
PENDING_SAVED = "Recorded as pending: nothing it sets applies yet, and no one is asked to confirm."
NAMED = 3  # questions spelled out on one summary line


def plural(count: int, noun: str, many: str = "") -> str:
    return f"{count} {noun if count == 1 else many or noun + 's'}"


def said(snapshot: Snapshot, decision: str) -> str:
    """The question's own text, quoted; the address when it has none."""
    entry = snapshot.entries.get(decision)
    return exact(entry.value("says")) if entry is not None and entry.has("says") else exact(decision)


def question(snapshot: Snapshot, decision: str) -> str:
    return f"{said(snapshot, decision)} [{decision}]"


def label(snapshot: Snapshot, decision: str, option: str) -> str:
    entry = snapshot.entries.get(decision)
    found = next((item for item in entry.options() if item.text("id") == option), None) if entry is not None else None
    return exact(found.value("label")) if found is not None and found.has("label") else exact(option)


def named(snapshot: Snapshot, decisions: Iterable[str]) -> str:
    ordered = list(decisions)
    shown = ", ".join(said(snapshot, decision) for decision in ordered[:NAMED])
    return shown + (f" and {len(ordered) - NAMED} more" if len(ordered) > NAMED else "")


def why(snapshot: Snapshot, changes: Iterable[ReasonChange], reasons: Iterable[str]) -> str:
    """Why one decision is to be confirmed: the changed reasons in labels, then review's own reasons without event ids."""
    parts = [
        f"answered while [{change.cited}] was {label(snapshot, change.cited, change.was)}; "
        f"it is now {label(snapshot, change.cited, change.now)}"
        for change in changes
    ]
    parts.extend(re.sub(r" since [0-9a-f]{32}", " since it was answered", reason) for reason in sorted(reasons))
    return "; ".join(parts)


def to_confirm(snapshot: Snapshot, rows: Mapping[str, str]) -> list[str]:
    return [f"To confirm now ({len(rows)}):", *(f"  {question(snapshot, decision)}, {reason}" for decision, reason in sorted(rows.items()))]
