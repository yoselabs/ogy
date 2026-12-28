from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import literal_data
from ogy.entries.qualified_ids import retired_keys
from ogy.entries.records import record_data
from ogy.events.bases import unbased_follows
from ogy.events.history_keys import require

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.entries.records import Record
    from ogy.entries.values import Value

IDENTITY_LENGTH = 32


class Side(NamedTuple):
    entry: Record
    commit: str
    author: str
    at: str


class Sides(NamedTuple):
    events: dict[str, Value]
    content: dict[str, Value]
    authors: dict[str, str]


def side_events(address: str, base: Record, sides: tuple[Side, ...], events: Mapping[str, Record]) -> Sides:
    started = record_data(base)
    before = fingerprint(started)
    found = Sides({}, {before: started}, {})
    for side in sides:
        value = record_data(side.entry)
        after = fingerprint(value)
        if after == before:
            continue
        require(not retired_keys(address, started, value), "one side took a part of it away")
        parts: list[Value] = [address, before, after, side.commit]
        identity = fingerprint(parts)[-IDENTITY_LENGTH:]
        found.content[after] = value
        found.authors[identity] = side.author
        found.events[identity] = {
            "operation": "put",
            "at": side.at,
            "where": "unknown",
            "by": "agent",
            "note": f"{side.author}'s side of a Git merge",
            "before": {address: before},
            "after": {address: after},
            "base": {address: literal_data(value)},
            **({"follows": follows} if (follows := unbased_follows(events, address)) else {}),
        }
    require(bool(found.events), "neither side changed it")
    return found
