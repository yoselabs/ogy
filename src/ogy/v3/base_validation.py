"""Verify each stored base against its predecessor and its authored event diff."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.bases import carried
from ogy.v3.history_events import require
from ogy.v3.model import literal_data, same_literal
from ogy.v3.values import Unresolved, Value, is_missing

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from ogy.v3.model import Record


def validate_bases(
    events: Mapping[str, Record], entries: dict[str, Record], resolve: Callable[[str, str, dict[str, Record]], dict[str, Value]]
) -> None:
    for event in events.values():
        for target, base in event.child("base").data.items():
            previous = [edge.text("event") for edge in event.records("follows") if edge.text("target") == target]
            before = event.child("before").value(target)
            old: Value = resolve(target, before, entries) if isinstance(before, str) else Unresolved.MISSING
            if previous:
                expected = events[previous[0]].child("base").value(target)
                if event.text("operation") != "answer":
                    after = event.child("after").value(target)
                    new: Value = resolve(target, after, entries) if isinstance(after, str) else Unresolved.MISSING
                    expected = carried(Unresolved.MISSING if expected is None else expected, old, new)
            else:
                require(
                    event.text("operation") == "answer" and event.text("condition") != "pending",
                    f"independent base must start with an effective answer: {target}",
                )
                expected = old
            expected = None if is_missing(expected) else literal_data(expected)
            require(same_literal(base, expected), f"stored independent base differs from event change: {target}")
