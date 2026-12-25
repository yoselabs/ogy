"""Which answered cards a candidate batch would reopen, and the batch members that do it."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.review.review_history import review_base, review_changes

if TYPE_CHECKING:
    from ogy.entries.batch import BatchMember
    from ogy.storage.snapshot import Snapshot

__all__ = ["reopened_lines"]


def reopened_lines(before: Snapshot, after: Snapshot, members: tuple[BatchMember, ...]) -> list[str]:
    """One line per answered, closed card of `before` that is open in `after`, naming its reasons and the members behind them."""
    answered = sorted({answer.decision for answer in review_base(before).answers} & after.entries.keys())
    if not answered:
        return []
    closed = review_base(before)
    opened = review_base(after)
    lines = []
    for address in answered:
        if review_changes(before, address, closed):
            continue
        reasons = review_changes(after, address, opened)
        if not reasons:
            continue
        causes = [m for m in members if m.address == address or any(m.address in reason for reason in reasons)] or list(members)
        by = ", ".join(sorted({f"{m.address} {m.operation}" for m in causes})) or "the batch"
        lines.append(f"reopens {address} by {by}: {'; '.join(reasons)}")
    return lines
