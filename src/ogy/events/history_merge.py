"""Changes made apart to different fields are one history, not a fork; those sharing a field wait for the owner.

The hash chain: events and their `follows` edges are stored as written and no merge event is made. Until the next write an entry
has several chain heads; what it holds is the version both lines started from plus every change in force, and the live entry must
equal exactly that. The next event that touches it follows every head (several `follows` edges on one target, the only event
besides a resolve that may), so its `before` names the merged version and its base is the merged base. A resolve is one more
writer: it writes what the owner chose on each disputed field, after every event it saw. Lines that changed one field (with the
same value too), answered one card, or took the entry away or created it while the other line wrote it stay a fork.
"""

from __future__ import annotations

from itertools import combinations
from typing import TYPE_CHECKING, NamedTuple

from ogy.entries.fields import carried, changed_values, same_field_changed
from ogy.entries.model import same_literal
from ogy.entries.values import Unresolved, Value, is_missing
from ogy.events.history_chain import chain_parents, chain_shape, loose_observations
from ogy.events.history_events import require
from ogy.events.history_writes import (
    CARD,
    Ledger,
    agreed,
    assigned,
    assignments,
    at,
    chosen_option,
    covered,
    event_writes,
    in_chain,
    legacy,
    overlap,
    related,
    restated,
)
from ogy.events.set_aside import set_aside

if TYPE_CHECKING:
    from collections.abc import Collection, Mapping

    from ogy.entries.model import Record
    from ogy.events.history_writes import Write


class Merged(NamedTuple):
    image: Value  # the entry's content, MISSING when it is absent
    base: Value  # the independent content, as stored in an event's `base` (None when absent)


def touching(ledger: Ledger, target: str) -> set[str]:
    """The events that wrote on the entry: a pending answer only to its own card, where it is what the owner said."""
    found = ledger.memo.get(("touching", target))
    if found is None:
        found = ledger.memo[("touching", target)] = {
            key
            for key, event in ledger.named(target).items()
            if event.text("condition") != "pending" or event.child("choice").text("decision") == target
        }
    assert isinstance(found, set)  # noqa: S101 - the memo holds what was stored above
    return found


def aside_within(ledger: Ledger, keys: Collection[str]) -> frozenset[str]:
    memo = ("aside", frozenset(keys))
    found = ledger.memo.get(memo)
    if found is None:
        found = ledger.memo[memo] = set_aside({key: ledger.events[key] for key in keys})
    assert isinstance(found, frozenset)  # noqa: S101 - the memo holds what was stored above
    return found


def competing(ledger: Ledger, target: str, keys: Collection[str]) -> list[list[Write]]:
    """The groups of changes among `keys` that never saw each other and share a field: one question each."""
    found = [write for key in sorted(set(keys) & touching(ledger, target)) for write in event_writes(ledger, key, target)]
    writes = restated(ledger, found)
    aside = aside_within(ledger, ledger.events.keys())  # a settlement need not touch the entry to have dropped an answer
    live = [
        write
        for write in writes
        if not covered(ledger, write, writes) and not (write.event in aside and (write.path == CARD or not write.changed))
    ]
    groups: list[list[int]] = []
    for left, right in combinations(range(len(live)), 2):
        one, other = live[left], live[right]
        if one.event in ledger.ancestors[other.event] or other.event in ledger.ancestors[one.event]:
            continue
        if not (one.changed or other.changed or one.needs or other.needs) or agreed(one, other) or not overlap(one, other):
            continue
        joined = [group for group in groups if left in group or right in group]
        groups = [group for group in groups if group not in joined]
        groups.append(sorted({left, right, *(item for group in joined for item in group)}))
    return [[live[index] for index in group] for group in sorted(groups)]


def version(ledger: Ledger, key: str, target: str, side: str) -> Value:
    return ledger.version(key, target, side)


def origin_of(ledger: Ledger, lines: Mapping[str, frozenset[str]]) -> str | None:
    """The version every side started from: the latest event all of `lines` follow, or the one before they part. A resolve is
    added up again from what it saw, never taken at its word; an older one kept a whole line and starts the sum itself."""

    def starts(key: str) -> bool:
        event = ledger.events[key]
        if event.text("operation") == "resolve":
            return legacy(event)
        return lines[key] <= common

    common = {key for key in lines if all(key in lines[other] or other in lines[key] for other in lines)}
    return max((key for key in common if starts(key)), key=lambda key: len(lines[key]), default=None)


def common_to(ledger: Ledger, keys: Collection[str]) -> set[str]:
    histories = [ledger.ancestors[key] for key in keys]
    return set(histories[0].intersection(*histories[1:])) if histories else set()


def settled_base(ledger: Ledger, key: str, target: str, base: Value) -> Value:
    """A resolve's effect on the independent content: what an answer in force holds stays out of it, anything else is written in."""
    event = ledger.events[key]
    claim = event.child("resolve")
    if "keep" in claim.data:
        kept = event.child("base").value(target)
        for path, _ in assignments(ledger, key, target):
            if path != CARD:
                base = assigned(base, path, at(kept, path))
        return base
    aside = aside_within(ledger, ledger.ancestors[key])
    for choice in claim.records("choices"):
        path = tuple(choice.strings("field"))
        if choice.text("target") != target or path == CARD:
            continue
        option = chosen_option(choice)
        value = option.data.get("value", Unresolved.MISSING)
        holders = option.strings("events")
        if holders and not all(name not in aside and holds(ledger, name, target, path, ledger.ancestors[key]) for name in holders):
            base = assigned(base, path, value)
            continue
        everyone = [name for item in choice.records("shown") for name in item.strings("events")]
        standing = common_to(ledger, everyone) - set(choice.strings("set_aside"))
        if not holders and not any(name not in aside and holds(ledger, name, target, path, ledger.ancestors[key]) for name in standing):
            base = assigned(base, path, value)  # "as before", held by no answer in force: it is the entry's own content
            continue
        found = fold(ledger, target, standing)
        base = assigned(base, path, value if found is None else at(found.base, path))
    return base


def holds(ledger: Ledger, key: str, target: str, path: tuple[str, ...], seen: Collection[str]) -> bool:
    """Whether `key` is an answer whose option sets this field: its prescription holds the value, not the independent content."""
    return ledger.events[key].text("operation") == "answer" and any(related(path, other) for other in ledger.held(key, target, seen))


def applied(ledger: Ledger, key: str, target: str, image: Value) -> Value:
    """`image` after this event."""
    if ledger.events[key].text("operation") != "resolve":
        return carried(image, version(ledger, key, target, "before"), version(ledger, key, target, "after"))
    for path, value in assignments(ledger, key, target):
        if path != CARD:
            image = assigned(image, path, value)
    return image


def fold(ledger: Ledger, target: str, keys: Collection[str]) -> Merged | None:
    """The sum of the chain events among `keys`, in causal order; None when they start from different versions."""
    memo = ("fold", target, frozenset(keys))
    if memo not in ledger.memo:
        ledger.memo[memo] = summed(ledger, target, keys)
    found = ledger.memo[memo]
    assert found is None or isinstance(found, Merged)  # noqa: S101 - the memo holds what was stored above
    return found


def only(one: Mapping[tuple[str, ...], Value], other: Mapping[tuple[str, ...], Value]) -> dict[tuple[str, ...], Value]:
    """The changes of `one` that `other` did not make alike."""
    return {path: value for path, value in one.items() if path not in other or not same_literal(other[path], value)}


def parted(ledger: Ledger, target: str, firsts: Collection[str], starts: list[Value]) -> Value:
    """The one version lines that start apart add up to: an edit of an entry nothing tracked yet writes no event, so it shows only
    against the version of the last answer both lines saw. MISSING without that version, or when two lines edited one field."""
    shared = common_to(ledger, firsts) & touching(ledger, target)
    last = [key for key in shared if not any(key != other and key in ledger.ancestors[other] for other in shared)]
    seen = [version(ledger, key, target, "after") for key in last]
    if not seen or is_missing(seen[0]) or not all(same_literal(seen[0], other) for other in seen):
        return Unresolved.MISSING
    for left, right in combinations([changed_values(seen[0], start) for start in starts], 2):
        if same_field_changed(only(left, right), right) or same_field_changed(only(right, left), left):
            return Unresolved.MISSING
    image = seen[0]
    for start in starts:
        image = carried(image, seen[0], start)
    return image


def summed(ledger: Ledger, target: str, keys: Collection[str]) -> Merged | None:
    chain = {key for key in keys if in_chain(ledger.events[key], target)}
    if not chain:
        return None
    lines = {key: ledger.ancestors[key] & chain for key in chain}
    origin = origin_of(ledger, lines)
    # Changes made apart apply in the order they were written, so that added members are stored in one order.
    rest = sorted(
        chain - lines.get(origin, set()) if origin else chain,
        key=lambda key: (len(ledger.ancestors[key]), ledger.events[key].text("at"), key),
    )
    if origin:
        image = version(ledger, origin, target, "after")
        stored = ledger.events[origin].child("base")
        # An entry nothing tracked yet has no base: all of what it held is its own content.
        base = stored.value(target) if target in stored.data else image
        base = Unresolved.MISSING if base is None else base
    else:
        firsts = [key for key in rest if not chain_parents(ledger.events, ledger.events[key], target)]
        # An event that saw a change starts nothing, also where what it saw had no base to chain to.
        starts = [version(ledger, key, target, "before") for key in firsts if not lines[key] - {key}]
        if not starts:
            return None
        image = base = starts[0]
        if not all(same_literal(starts[0], other) for other in starts):
            image = base = parted(ledger, target, firsts, starts)
            if is_missing(image):
                return None
    for key in rest:
        if ledger.events[key].text("operation") == "resolve":
            base = settled_base(ledger, key, target, base)
        elif ledger.events[key].text("operation") != "answer":
            base = carried(base, version(ledger, key, target, "before"), version(ledger, key, target, "after"))
        image = applied(ledger, key, target, image)
    return Merged(image, None if is_missing(base) else base)


def consistent(ledger: Ledger, target: str, keys: Collection[str]) -> bool:
    """Whether each event started from the sum of what it follows."""
    chain = {key for key in keys if in_chain(ledger.events[key], target)}
    for key in chain:
        earlier = (ledger.ancestors[key] & chain) - {key}
        if ledger.events[key].text("operation") == "resolve":
            found = fold(ledger, target, earlier | {key})
            if found is None or not same_literal(found.image, version(ledger, key, target, "after")):
                return False
        elif earlier:
            found = fold(ledger, target, earlier)
            if found is None or not same_literal(found.image, version(ledger, key, target, "before")):
                return False
    return True


def merged_lines(ledger: Ledger, target: str, keys: Collection[str]) -> Merged | None:
    """The one version the events `keys` (with everything they follow) add up to, or None when their lines do not merge."""
    if competing(ledger, target, keys) or not consistent(ledger, target, keys):
        return None
    return fold(ledger, target, keys)


def with_history(ledger: Ledger, keys: Collection[str]) -> set[str]:
    return set().union(*(ledger.ancestors[key] for key in keys))


def merged_heads(ledger: Ledger, target: str, live: Value) -> bool:
    """Whether the parted lines of `target` merge and, while no event joins them, the live entry is exactly their sum."""
    shape = chain_shape(ledger, target)
    if not (shape.competing or shape.split or len(shape.tips) > 1):
        return False
    found = merged_lines(ledger, target, with_history(ledger, shape.nodes) & touching(ledger, target))
    return found is not None and (len(shape.tips) == 1 or same_literal(found.image, live))


def follows_on(event: Record, target: str) -> bool:
    return any(edge.text("target") == target for edge in event.records("follows"))


def untracked_tips(ledger: Ledger, target: str, found: tuple[tuple[str, ...], Value] | None) -> set[str]:
    """What the next write must follow besides the chain: changes made apart while nothing tracked the entry."""
    changing = {key for key in touching(ledger, target) if any_change(ledger, target, (key, key))}
    if found is None:
        tops = {key for key in changing if not any(key != other and key in ledger.ancestors[other] for other in changing)}
        return tops if len(tops) > 1 else set()
    seen = with_history(ledger, found[0])
    began = any(
        target in ledger.events[key].child("base").data
        and follows_on(ledger.events[key], target)
        and not chain_parents(ledger.events, ledger.events[key], target)
        for key in seen
    )
    strays = changing - seen if began else set()
    return {*found[0], *strays} if strays else set()


def with_strays(ledger: Ledger, target: str, found: tuple[tuple[str, ...], Value] | None) -> tuple[tuple[str, ...], Value] | None:
    """The chain head, joined with the changes made apart while the entry was untracked."""
    tips = untracked_tips(ledger, target, found)
    if not tips:
        return found
    joined = merged_lines(ledger, target, with_history(ledger, tips) & touching(ledger, target))
    return found if joined is None else (tuple(sorted(tips)), joined.base)


def unadded(ledger: Ledger, target: str, keys: Collection[str], pair: tuple[str, str], live: Value) -> bool:
    """Whether the file lost one of two changes made apart: with one of them unchanging, only the other can be lost."""
    changed = [key for key in pair if any_change(ledger, target, (key, key))]
    if len(changed) == 1:
        return same_literal(version(ledger, changed[0], target, "before"), live)
    found = fold(ledger, target, keys)
    return found is None or not same_literal(found.image, live)


def validate_order(
    ledger: Ledger, participants: Mapping[str, set[str]], live: Mapping[str, Value], *, forks: dict[str, tuple[str, ...]] | None
) -> None:
    """Two events on one entry, neither after the other, are a fork unless they share no field and their lines add up."""
    for target, keys in sorted(participants.items()):
        loose = loose_observations(ledger, target)
        apart = [
            (left, right)
            for left, right in combinations(sorted(keys), 2)
            if left not in ledger.ancestors[right] and right not in ledger.ancestors[left]
        ]
        if not apart:
            continue
        clashing = {write.event for group in competing(ledger, target, keys) for write in group}
        based = {key for key in keys if target in ledger.events[key].child("base").data}
        joins = [
            ledger.ancestors[key]
            for key in keys
            if ledger.events[key].text("operation") == "resolve" or (key in based and follows_on(ledger.events[key], target))
        ]
        for left, right in apart:
            # Unordered and outside the chain: nothing adds them up, unless a resolve saw both.
            joined = any({left, right} <= seen for seen in joins)
            if (
                not joined
                and not (loose | based) & {left, right}
                and any_change(ledger, target, (left, right))
                and unadded(ledger, target, keys, (left, right), live.get(target, Unresolved.MISSING))
            ):
                clashing |= {left, right}
        if clashing:
            require(forks is not None, f"history conflict: fork for {target}: {', '.join(sorted(clashing))} need the owner's choice")
            if forks is not None:
                forks[target] = tuple(sorted({*forks.get(target, ()), *clashing}))


def lagging(ledger: Ledger, target: str, live: Value) -> tuple[str, ...]:
    """The last events of a settled entry whose file holds an earlier version than their sum, else none. Git keeps a branch's
    file where a settlement put the old value back, and only the sum says so."""
    keys = touching(ledger, target)
    if not any(ledger.events[key].text("operation") == "resolve" and not legacy(ledger.events[key]) for key in keys):
        return ()
    found = merged_lines(ledger, target, keys)
    if found is None or is_missing(found.image) or is_missing(live) or same_literal(found.image, live):
        return ()
    refs = {ledger.events[key].child(side).value(target) for key in keys for side in ("before", "after")}
    if not any(isinstance(ref, str) and same_literal(ledger.images(target, ref), live) for ref in refs):
        return ()  # no version at all: a hand edit, refused where it is written over
    return tuple(sorted(key for key in keys if not any(key != other and key in ledger.ancestors[other] for other in keys)))


def mark_lagging(ledger: Ledger, live: Mapping[str, Value], forks: dict[str, tuple[str, ...]]) -> None:
    """A settled entry whose file lags is open like a fork: nothing is written on it until `resolve` writes the sum."""
    for target, image in sorted(live.items()):
        if target not in forks and (last := lagging(ledger, target, image)):
            forks[target] = last


def any_change(ledger: Ledger, target: str, keys: tuple[str, str]) -> bool:
    return any(ledger.events[key].child("before").value(target) != ledger.events[key].child("after").value(target) for key in keys)
