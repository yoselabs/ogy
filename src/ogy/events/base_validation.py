"""Verify each stored base against its predecessor and its authored event diff."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.entries.fields import carried
from ogy.entries.model import literal_data, same_literal
from ogy.entries.values import Unresolved, Value, is_missing
from ogy.events.history_chain import ancestry, chain_parents
from ogy.events.history_events import require
from ogy.events.history_merge import merged_lines

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from ogy.entries.model import Record


def joined_base(events: Mapping[str, Record], event: Record, target: str, before: Value, images: Callable[[str], Value]) -> Value:
    """The base an event that joins lines starts from; it must have seen exactly their merged version."""
    edges = {name: chain_parents(events, other, target) for name, other in events.items() if target in other.child("base").data}
    seen = set().union(*(ancestry(edges, parent) for parent in chain_parents(events, event, target)))
    found = merged_lines(events, target, seen, images)
    require(
        found is not None and same_literal(found.image, before),
        f"history conflict: fork for {target}: multiple predecessors that do not merge",
    )
    return Unresolved.MISSING if found is None or found.base is None else found.base


def validate_bases(
    events: Mapping[str, Record], entries: dict[str, Record], resolve: Callable[[str, str, dict[str, Record]], dict[str, Value]]
) -> None:
    for event in events.values():
        for target, base in event.child("base").data.items():
            previous = chain_parents(events, event, target)
            before = event.child("before").value(target)
            old: Value = resolve(target, before, entries) if isinstance(before, str) else Unresolved.MISSING
            if len(previous) > 1 and event.text("operation") != "resolve":
                expected = joined_base(events, event, target, old, lambda ref, target=target: resolve(target, ref, entries))
                if event.text("operation") != "answer":
                    after = event.child("after").value(target)
                    expected = carried(expected, old, resolve(target, after, entries) if isinstance(after, str) else Unresolved.MISSING)
            elif previous:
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
