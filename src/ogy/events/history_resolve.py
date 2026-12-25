"""One owner choice ends a fork of one target: the resolve event joins the competing tips and keeps one line."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.entries.fingerprints import entry_image
from ogy.entries.forks import fork_seen
from ogy.events.history_chain import ancestry, chain_parents, chain_shape
from ogy.events.history_events import require

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.entries.model import Record, Value

UNCOUNTED = frozenset({"put", "convert", "resolve"})  # a line whose events change only the target and carry no assent can be set aside


def losing_line(events: Mapping[str, Record], target: str, tips: list[str], keep: str) -> set[str]:
    """The events only the discarded tips lead from: they stay stored but nothing counts them."""
    nodes = chain_shape(events, target).nodes
    parents = {key: chain_parents(events, event, target) for key, event in nodes.items()}
    kept = ancestry(parents, keep)
    return {key for tip in tips if tip != keep for key in ancestry(parents, tip)} - kept


def refuse_unsupported(events: Mapping[str, Record], target: str, line: set[str]) -> None:
    for key in sorted(line):
        event = events[key]
        operation = event.text("operation")
        require(
            operation in UNCOUNTED,
            f"cannot resolve {target}: the discarded line holds {operation} event {key}; competing answers need the later resolve slice",
        )
        require(
            set(event.child("before").data) == {target},
            f"cannot resolve {target}: discarded event {key} also touches {', '.join(sorted(set(event.child('before').data) - {target}))};"
            " connected targets need the later resolve slice",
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
    """The resolve event for one forked target, or the reason it cannot be made; nothing is written here."""
    require(target in forks, f"no history fork for {target}")
    require(seen == fork_seen(target, forks[target]), f"stale --seen: the fork of {target} changed or was not shown; read it again")
    shape = chain_shape(events, target)
    tips = sorted(shape.tips)
    require(len(tips) >= 2, f"cannot resolve {target}: its fork is not a split of the chain (events {', '.join(forks[target])})")
    require(keep in tips, f"--keep must name one of the competing tips of {target}: {', '.join(tips)}")
    refuse_unsupported(events, target, losing_line(events, target, tips, keep))
    live = entry_image(entries, target)
    require(live is not None, f"cannot resolve {target}: it is not a live entry; a withdrawn target needs the later resolve slice")
    base = events[keep].child("base").value(target)
    require(isinstance(base, dict), f"cannot resolve {target}: the kept line has no content to keep")
    return {
        "operation": "resolve",
        "where": where,
        "by": "owner",
        "before": {target: live},
        "after": {target: live},
        "base": {target: base},
        "follows": [{"event": tip, "target": target} for tip in tips],
        "resolve": {"target": target, "tips": list(tips), "keep": keep, "seen": seen},
        "said": said,
    }
