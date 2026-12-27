"""An entry nothing tracked yet, edited on both sides of a Git merge, as two events made apart: what Git holds of each side is
written into the history, so the owner's choice between them is an ordinary settlement. The same sides give the same events,
so the choices shown are the choices written."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple, cast

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import literal_data, record_data
from ogy.entries.qualified_ids import retired_keys
from ogy.events.bases import unbased_follows
from ogy.events.history_events import require

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.entries.model import Record, Value

IDENTITY_LENGTH = 32


class Side(NamedTuple):
    entry: Record
    commit: str  # the commit that last changed the file on this side
    author: str
    at: str


class Sides(NamedTuple):
    events: dict[str, Value]
    content: dict[str, Value]
    authors: dict[str, str]  # by event: the stored events name nobody


def side_events(address: str, base: Record, sides: tuple[Side, ...], events: Mapping[str, Record]) -> Sides:
    """Each follows the answers recorded on the entry so far, as the first write of an untracked entry does."""
    started = record_data(base)
    before = fingerprint(started)
    found = Sides({}, {before: started}, {})
    for side in sides:
        value = record_data(side.entry)
        after = fingerprint(value)
        if after == before:
            continue
        require(not retired_keys(address, started, value), "one side took a part of it away")
        identity = fingerprint(cast("Value", [address, before, after, side.commit]))[-IDENTITY_LENGTH:]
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
