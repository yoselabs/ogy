"""One owner choice ends a fork: the resolve event joins the competing tips of every connected target and keeps one line."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.entries.fingerprints import entry_image
from ogy.entries.forks import fork_seen
from ogy.events.history_chain import ancestry
from ogy.events.history_events import require
from ogy.events.set_aside import order

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.entries.model import Record, Value

SETTLED = frozenset({"put", "convert", "resolve", "answer"})  # a withdrawal or a move on a discarded line is not set aside here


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
            f"cannot resolve {target}: the discarded line holds {operation} event {key};"
            " only put, convert, answer and resolve events are set aside",
        )
        if operation == "answer":
            decision = event.child("choice").text("decision")
            held = any(
                events[name].text("operation") == "answer" and events[name].child("choice").text("decision") == decision
                for name in lines.kept
            )
            require(
                held,
                f"cannot resolve {target}: the discarded line holds the only answer to {decision} (event {key}); setting it aside would"
                " reopen the card, and what the owner wants then is not decided",
            )
        extra = set(event.child("before").data) - connected
        require(
            not extra,
            f"cannot resolve {target}: discarded event {key} also changes {', '.join(sorted(extra))}, which no fork joins;"
            " what the owner wants for that change is not decided",
        )
    delegating = {key for key, event in events.items() if event.has("delegated") and event.text("delegated") in lines.discarded}
    require(
        not delegating - lines.discarded,
        f"cannot resolve {target}: an answer that stays ({', '.join(sorted(delegating - lines.discarded))})"
        " was given under an answer set aside",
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
) -> dict[str, Value]:
    """The resolve event for one fork and every target it connects, or the reason it cannot be made; nothing is written here."""
    require(target in forks, f"no history fork for {target}")
    require(seen == fork_seen(target, forks[target]), f"stale --seen: the fork of {target} changed or was not shown; read it again")
    shown = set(forks[target])
    connected = sorted(name for name, keys in forks.items() if shown & set(keys))
    parents = order(events)
    leading = {name: tips_of(set(forks[name]), parents) for name in connected}
    for name in connected:
        require(
            set(forks[name]) <= shown,
            f"cannot resolve {target}: it is joined to {name}, whose fork shows events not shown with it; resolve {name} first",
        )
        require(len(leading[name]) >= 2, f"cannot resolve {name}: its fork is not a split of the chain (events {', '.join(forks[name])})")
        require(keep in leading[name], f"--keep must name one of the competing tips of {name}: {', '.join(sorted(leading[name]))}")
    tips = sorted(set().union(*leading.values()))
    lines = Lines(events, tips, keep)
    refuse_discarded(lines, set(connected), target)
    live = {name: entry_image(entries, name) for name in connected}
    missing = sorted(name for name, image in live.items() if image is None)
    require(
        not missing, f"cannot resolve {target}: {', '.join(missing)} is not a live entry; a withdrawn target needs the later resolve slice"
    )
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
        "before": dict(live),
        "after": dict(live),
        "base": bases,
        "follows": [{"event": tip, "target": name} for name in connected for tip in sorted(leading[name])],
        "resolve": {"targets": list(connected), "tips": list(tips), "keep": keep, "seen": seen, "discarded": [*sorted(lines.discarded)]},
        "said": said,
    }
