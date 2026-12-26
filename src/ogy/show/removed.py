"""The kept copy of an entry or a named part that is out of the base: its last text, why, who and where (ogy-hsyb3)."""

from __future__ import annotations

from typing import TYPE_CHECKING

import any_yaml

from ogy.entries.model import literal_data, record_data
from ogy.entries.qualified_ids import part_address, part_values
from ogy.events.returns import loss_ledger
from ogy.events.speaker import display_name

if TYPE_CHECKING:
    from ogy.entries.model import Value
    from ogy.events.returns import Loss
    from ogy.storage.snapshot import Snapshot


def part_view(snapshot: Snapshot, address: str) -> str | None:
    """A live named part, such as `term/reservation#facts/until`; None when the base holds none at `address`."""
    owner = address.partition("#")[0]
    if owner == address or (entry := snapshot.entries.get(owner)) is None:
        return None
    for key, value in part_values(record_data(entry), entry.text("kind"), owner, effects=False):
        if part_address(*key) == address:
            return f"part: {address}\n" + any_yaml.dump(literal_data(value))
    return None


def removed_view(snapshot: Snapshot, address: str) -> str | None:
    """None when nothing removed answers to `address`."""
    found = loss_ledger(snapshot.history, snapshot.entries)
    events = snapshot.history.events
    matches = [
        (events[loss.event].text("at"), loss.event, key, loss)
        for key in found.out
        for loss in found.losses[key]
        if address == (loss.address if key[0] == "entries" else part_address(*key))
    ]
    if not matches:
        return None
    _, event_id, key, loss = max(matches, key=lambda match: match[:2])
    event = events[event_id]
    how = f"{loss.decision} -> {loss.option} (answer)" if loss.decision else event.text("operation")
    return (
        f"removed: {address}\n"
        f"removed by: {how}, event {event_id}\n"
        f"at: {event.text('at')}, by {display_name(event)}\n"
        f"where: {event.text('where')}\n"
        f"reason: {event.text('reason') or event.text('said') or event.text('note')}\n"
        "kept copy:\n" + any_yaml.dump(literal_data(kept(loss, key)))
    )


def kept(loss: Loss, key: tuple[str, str]) -> Value:
    if key[0] == "entries":
        return loss.old
    kind = loss.address.partition("/")[0]
    return dict(part_values(loss.old, kind, loss.address, effects=False))[key]
