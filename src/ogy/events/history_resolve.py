"""One owner choice ends a fork: the resolve event joins the competing tips of every connected target and keeps one line."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.entries.fields import Path, prescribed_fields
from ogy.entries.fingerprints import entry_image
from ogy.entries.forks import fork_seen
from ogy.entries.model import record_data, same_literal
from ogy.events.history_chain import ancestry
from ogy.events.history_events import require
from ogy.events.history_losses import set_aside_changes, undisputed
from ogy.events.set_aside import order

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from ogy.entries.model import Record, Value
    from ogy.events.history_losses import Change

SETTLED = frozenset({"put", "convert", "resolve", "answer"})  # a withdrawal or a move on a discarded line is not set aside here
WAY_OUT = "Undo the merge in Git and make the change again on top; nothing was changed"


class Lines:
    """The line each tip leads, over every event any of them follows or supersedes."""

    def __init__(self, events: Mapping[str, Record], tips: list[str], keep: str) -> None:
        self.events = events
        self.parents = order(events)
        others = [tip for tip in tips if tip != keep]
        kept, lost = ancestry(self.parents, keep), {name for tip in others for name in ancestry(self.parents, tip)}
        self.discarded = lost - kept
        self.kept = kept - lost


def tips_of(keys: set[str], parents: Mapping[str, list[str]]) -> set[str]:
    """The events of a fork that no other event of it follows."""
    later = {name for key in keys for name in ancestry(parents, key) - {key}}
    return keys - later


def refuse_discarded(lines: Lines, connected: set[str], target: str) -> None:
    events = lines.events
    for key in sorted(lines.discarded):
        event = events[key]
        operation = event.text("operation")
        require(
            operation in SETTLED,
            f"cannot resolve {target}: the side that would be set aside removed, moved or withdrew something ({operation} {key},"
            f" made in {event.text('where')}), and resolve cannot take that back yet. {WAY_OUT}",
        )
        # A target an event only restates (the card of an answer) is not changed by setting that event aside.
        before, after = event.child("before").data, event.child("after").data
        extra = {name for name, ref in before.items() if not same_literal(ref, after[name])} - connected
        require(
            not extra,
            f"cannot resolve {target}: the side that would be set aside also changed {', '.join(sorted(extra))}, which is not part of"
            f" this clash (event {key}), and resolve cannot take that change back yet. {WAY_OUT}",
        )
    delegating = {key for key, event in events.items() if event.has("delegated") and event.text("delegated") in lines.discarded}
    require(
        not delegating - lines.discarded,
        f"cannot resolve {target}: an answer that stays ({', '.join(sorted(delegating - lines.discarded))})"
        " was given under an answer set aside",
    )


def unrecorded(entry: Record, versions: list[Value]) -> list[str]:
    """The fields of a live entry that no recorded version holds: writing over the file would lose them."""
    known = [dict(prescribed_fields(version)) for version in versions]
    return sorted(
        ".".join(path)
        for path, value in prescribed_fields(record_data(entry))
        if path and not any(path in version and same_literal(version[path], value) for version in known)
    )


def kept_versions(
    events: Mapping[str, Record],
    entries: Mapping[str, Record],
    connected: list[str],
    keep: str,
    version: Callable[[str, str], Value],
) -> dict[str, str]:
    """The version of each connected entry that the kept line leaves; the resolve writes the file from it."""
    kept = {}
    for name in connected:
        ref = events[keep].child("after").value(name)
        require(isinstance(ref, str), f"cannot resolve {name}: the line of --keep {keep} removed it; a removed target is not settled here")
        live = entries.get(name)
        if live is not None and entry_image(entries, name) != ref:
            cited = {side.value(name) for event in events.values() for side in (event.child("before"), event.child("after"))}
            lost = unrecorded(live, [version(name, other) for other in cited if isinstance(other, str)])
            require(
                not lost,
                f"cannot resolve {name}: the entry file matches no version either line recorded ({', '.join(lost)});"
                " put one side's file back; nothing was changed",
            )
        kept[name] = str(ref)
    return kept


def refuse_losses(
    events: Mapping[str, Record],
    changes: list[Change],
    keep: str,
    *,
    target: str,
    version: Callable[[str, str], Value],
    holds: Callable[[str, str], dict[Path, Value]],
) -> None:
    lost = undisputed(events, changes, keep, version=version, holds=holds)
    named = "; ".join(f"{change.words()} (edit {change.key}, made in {events[change.key].text('where')})" for change in lost)
    require(
        not lost,
        f"cannot resolve {target}: keeping {keep} would drop changes nobody disputed: {named}. For now, undo the merge in Git and"
        " make the change again on top; choosing each change by itself is not built yet; nothing was changed",
    )


def joined(forks: Mapping[str, tuple[str, ...]], target: str) -> list[str]:
    """The forked entries that share events with `target`'s, directly or through one another."""
    found, events = {target}, set(forks[target])
    while more := {name for name, keys in forks.items() if name not in found and events & set(keys)}:
        found |= more
        events.update(*(forks[name] for name in more))
    return sorted(found)


def settled_with(forks: Mapping[str, tuple[str, ...]], target: str) -> list[str]:
    """What one resolve of `target` settles. A joined fork that shows every other one is resolved first; where none does, each
    would send the owner to the next, so they settle together."""
    connected = joined(forks, target)
    every = set().union(*(forks[name] for name in connected))
    if any(not set(forks[name]) <= set(forks[target]) for name in connected):
        wider = [name for name in connected if set(forks[name]) == every]
        require(
            not wider,
            f"cannot resolve {target}: it is joined to {', '.join(wider)}, whose fork shows events not shown with it; resolve"
            f" {wider[0] if wider else target} first",
        )
    return connected


def require_common_tip(leading: Mapping[str, set[str]], target: str, keep: str) -> None:
    """One choice keeps one line everywhere: it must be a competing tip of every entry settled with `target`."""
    require(keep in leading[target], f"--keep must name one of the competing tips of {target}: {', '.join(sorted(leading[target]))}")
    missing = sorted(name for name, tips in leading.items() if keep not in tips)
    common = sorted(set.intersection(*leading.values()))
    choice = f"Keep {' or '.join(common)}; to keep that side instead, u" if common else "No one side covers them all. U"
    require(
        not missing,
        f"cannot resolve {target} by keeping {keep}: that side took no part in the clash on {', '.join(missing)}, which settles"
        f" together with it. {choice}{WAY_OUT[1:]}",
    )


def plan_resolve(
    events: Mapping[str, Record],
    entries: Mapping[str, Record],
    forks: Mapping[str, tuple[str, ...]],
    target: str,
    keep: str,
    *,
    seen: str,
    said: str,
    where: str,
    version: Callable[[str, str], Value],
    holds: Callable[[str, str], dict[Path, Value]],
) -> dict[str, Value]:
    """The resolve event for one fork and every target it connects, or the reason it cannot be made; nothing is written here."""
    require(target in forks, f"no history fork for {target}")
    require(seen == fork_seen(target, forks[target]), f"stale --seen: the fork of {target} changed or was not shown; read it again")
    connected = settled_with(forks, target)
    parents = order(events)
    leading = {name: tips_of(set(forks[name]), parents) for name in connected}
    for name in connected:
        require(len(leading[name]) >= 2, f"cannot resolve {name}: its fork is not a split of the chain (events {', '.join(forks[name])})")
    require_common_tip(leading, target, keep)
    tips = sorted(set().union(*leading.values()))
    lines = Lines(events, tips, keep)
    refuse_discarded(lines, set(connected), target)
    kept = kept_versions(events, entries, connected, keep, version)
    refuse_losses(events, set_aside_changes(events, lines.discarded, kept, version), keep, target=target, version=version, holds=holds)
    bases = {}
    for name in connected:
        if any(name in events[tip].child("base").data for tip in leading[name]):
            base = events[keep].child("base").value(name)
            based = ", ".join(sorted(tip for tip in leading[name] if name in events[tip].child("base").data))
            require(
                isinstance(base, dict),
                f"cannot resolve {name}: the line of --keep {keep} carries no content of {name} to keep (a side's first answer"
                f" records none); keep {based} instead, then give the answer you want with ogy answer",
            )
            bases[name] = base
    return {
        "operation": "resolve",
        "where": where,
        "by": "owner",
        "before": dict(kept),
        "after": dict(kept),
        "base": bases,
        "follows": [{"event": tip, "target": name} for name in connected for tip in sorted(leading[name])],
        "resolve": {"targets": list(connected), "tips": list(tips), "keep": keep, "seen": seen, "discarded": [*sorted(lines.discarded)]},
        "said": said,
    }
