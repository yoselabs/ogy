"""Two lines of one entry's history that changed different fields are one history, not a fork.

The hash chain: events and their `follows` edges are stored as written and no merge event is made. Until the next write an entry
has several chain heads; what it holds is the version both lines started from plus each line's changes, and the live entry must
equal exactly that. The next event that touches it follows every head (several `follows` edges on one target, the only event
besides a resolve that may), so its `before` names the merged version and its base is the merged base. `ogy show` lists every
event of both lines. Lines that changed one field (with the same value too), answered one card, or withdraw or convert the
entry while the other line writes it stay a fork.
"""

from __future__ import annotations

from itertools import combinations
from typing import TYPE_CHECKING, NamedTuple

from ogy.entries.fields import Path, carried, changed_values, same_field_changed
from ogy.entries.values import Unresolved, Value, is_missing, same_literal
from ogy.events.history_chain import ancestry, chain_parents, chain_shape, loose_observations, observation, rival_answers
from ogy.events.history_events import require

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from ogy.entries.model import Record

    Images = Callable[[str], Value]

SIDE_BY_SIDE = frozenset({"put", "answer"})


class Merged(NamedTuple):
    image: Value  # the entry's content, MISSING when it is absent
    base: Value  # the independent content, as stored in an event's `base` (None when absent)


def origin_of(events: Mapping[str, Record], lines: dict[str, set[str]]) -> str | None:
    """The version every side started from: the latest resolve all of `lines` share, else the last event before they part."""
    common = {key for key in lines if all(key in lines[other] or other in lines[key] for other in lines)}
    starts = [key for key in common if events[key].text("operation") == "resolve" or lines[key] <= common]
    return max(starts, key=lambda key: len(lines[key]), default=None)


def keeps_entry(event: Record, target: str) -> bool:
    """A put, an answer, or a removal of some part; a withdrawal or a conversion of the entry never runs beside another write."""
    operation = event.text("operation")
    return operation in SIDE_BY_SIDE or (operation == "remove" and isinstance(event.child("after").value(target), str))


def side_by_side(events: Mapping[str, Record], target: str, keys: tuple[str, str], changes: list[dict[Path, Value]]) -> bool:
    """Whether two events that never saw each other can both stand."""
    left, right = events[keys[0]], events[keys[1]]
    if any(not (keeps_entry(event, target) or observation(event, target)) for event in (left, right)):
        return False
    decision = left.child("choice").text("decision")
    if decision and rival_answers(left, right, decision):
        return False
    return not same_field_changed(changes[0], changes[1])


def merged_lines(events: Mapping[str, Record], target: str, keys: set[str], images: Images) -> Merged | None:
    """The one version the chain events `keys` (with everything they follow) add up to, or None when their lines do not merge."""
    parents = {key: chain_parents(events, events[key], target) for key in keys}
    lines = {key: ancestry(parents, key) for key in keys}
    origin = origin_of(events, lines)
    rest = sorted(keys - lines.get(origin, set()) if origin else keys, key=lambda key: (len(lines[key]), key))
    versions = {key: tuple(entry_version(events[key], target, side, images) for side in ("before", "after")) for key in rest}
    if origin:
        start = entry_version(events[origin], target, "after", images)
        base = events[origin].child("base").value(target)
        base = Unresolved.MISSING if base is None else base
    else:
        starts = [versions[key][0] for key in rest if not parents[key]]
        if not starts or is_missing(starts[0]) or not all(same_literal(starts[0], other) for other in starts):
            return None
        start = base = starts[0]
    changes = {key: changed_values(*versions[key]) for key in rest}
    for left, right in combinations(rest, 2):
        apart = left not in lines[right] and right not in lines[left]
        if apart and not side_by_side(events, target, (left, right), [changes[left], changes[right]]):
            return None
    for key in rest:
        seen = start
        for earlier in (name for name in rest if name in lines[key] and name != key):
            seen = carried(seen, *versions[earlier])
        if not same_literal(seen, versions[key][0]):
            return None
    image = start
    for key in rest:
        image = carried(image, *versions[key])
        if events[key].text("operation") != "answer":
            base = carried(base, *versions[key])
    return Merged(image, None if is_missing(base) else base)


def entry_version(event: Record, target: str, side: str, images: Images) -> Value:
    ref = event.child(side).value(target)
    return images(ref) if isinstance(ref, str) else Unresolved.MISSING


def merged_heads(events: Mapping[str, Record], target: str, images: Images, live: Value) -> bool:
    """Whether the parted lines of `target` merge and, while no event joins them, the live entry is exactly their sum."""
    shape = chain_shape(events, target)
    if not (shape.competing or shape.split or len(shape.tips) > 1):
        return False
    found = merged_lines(events, target, set(shape.nodes), images)
    return found is not None and (len(shape.tips) == 1 or same_literal(found.image, live))


def overruled_answer(
    events: Mapping[str, Record],
    target: str,
    keys: tuple[str, str],
    *,
    holds: Callable[[str, str], dict[Path, Value]],
    images: Callable[[str], Images],
) -> bool:
    """Whether one of two events is an answer holding a field of `target` that the other changed. An answer that confirms a value
    writes nothing, so no chain shows it, yet the other line overruled it."""
    for held, other in (keys, keys[::-1]):
        event = events[held]
        if event.text("operation") == "answer" and event.text("condition") != "pending" and target in event.child("base").data:
            changed = changed_values(*(entry_version(events[other], target, side, images(target)) for side in ("before", "after")))
            if changed and same_field_changed(holds(held, target), changed):
                return True
    return False


def validate_order(
    events: Mapping[str, Record],
    participants: Mapping[str, set[str]],
    closure: Mapping[str, set[str]],
    *,
    merged: Callable[[str], bool],
    overruled: Callable[[str, tuple[str, str]], bool],
    forks: dict[str, tuple[str, ...]] | None,
) -> None:
    """Two events on one entry, neither after the other, are a fork unless a resolve joins them or their lines merge."""
    for target, keys in sorted(participants.items()):
        loose = loose_observations(events, target)
        joins = [key for key in keys if events[key].text("operation") == "resolve"]
        for left, right in combinations(sorted(keys), 2):
            if right in closure[left] or left in closure[right] or any(key in closure[left] & closure[right] for key in joins):
                continue
            # Two answers to one card stay a fork however little they share.
            unordered = not loose & {left, right} or rival_answers(events[left], events[right], target)
            added_up = merged(target) and all(target in events[key].child("base").data for key in (left, right))
            if (unordered and not added_up) or overruled(target, (left, right)):
                require(forks is not None, f"history conflict: fork for {target}: {left} and {right} need explicit supersession")
                if forks is not None:
                    # What either side wrote on afterwards belongs to its line: the owner keeps or drops the line whole.
                    later = (closure[left] ^ closure[right]) & keys
                    forks[target] = tuple(sorted({*forks.get(target, ()), left, right, *later}))
