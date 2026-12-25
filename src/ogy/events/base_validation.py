"""Verify each stored base against its predecessor and its authored event diff."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.entries.model import literal_data, same_literal
from ogy.entries.values import Unresolved, Value, is_missing
from ogy.events.bases import carried
from ogy.events.history_chain import chain_parents
from ogy.events.history_events import require

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from ogy.entries.model import Record


def validate_bases(
    events: Mapping[str, Record], entries: dict[str, Record], resolve: Callable[[str, str, dict[str, Record]], dict[str, Value]]
) -> None:
    for event in events.values():
        for target, base in event.child("base").data.items():
            previous = chain_parents(events, event, target)
            before = event.child("before").value(target)
            old: Value = resolve(target, before, entries) if isinstance(before, str) else Unresolved.MISSING
            if previous:
                kept = event.child("resolve").text("keep")
                require(event.text("operation") != "resolve" or kept in previous, f"resolve keeps a line it does not follow: {target}")
                expected = events[kept if event.text("operation") == "resolve" else previous[0]].child("base").value(target)
                if event.text("operation") not in {"answer", "resolve"}:
                    after = event.child("after").value(target)
                    new: Value = resolve(target, after, entries) if isinstance(after, str) else Unresolved.MISSING
                    expected = carried(Unresolved.MISSING if expected is None else expected, old, new)
            elif event.text("operation") in {"put", "convert", "remove"}:
                after = event.child("after").value(target)
                require(isinstance(after, str), f"independent operation root requires an after-image: {target}")
                expected = resolve(target, after, entries) if isinstance(after, str) else Unresolved.MISSING
            else:
                require(event.text("condition") != "pending", f"independent base must start with an effective answer: {target}")
                expected = old
            expected = None if is_missing(expected) else literal_data(expected)
            require(same_literal(base, expected), f"stored independent base differs from event change: {target}")
