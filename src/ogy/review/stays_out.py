from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.effective.assignments import effective_answers
from ogy.entries.qualified_ids import part_address
from ogy.events.returns import loss_ledger, verdict
from ogy.review.transitions import base_of, edited

if TYPE_CHECKING:
    from ogy.storage.snapshot import Snapshot


def left_out(after: Snapshot, decision: str, option: str) -> list[str]:
    found = loss_ledger(after.history, after.entries)
    gone: dict[str, str] = {}
    for key in found.out:
        for loss in found.losses[key]:
            if (loss.decision, loss.option) == (decision, option):
                gone[loss.address if key[0] == "entries" else part_address(*key)] = loss.address
    return sorted(address for address, entry in gone.items() if address == entry or entry not in gone)


def story(addresses: list[str]) -> str:
    if not addresses:
        return ""
    shows = ", ".join(f"ogy show {address}" for address in addresses)
    if len(addresses) == 1:
        return f"{addresses[0]} stays out; its kept copy: {shows}"
    return f"{', '.join(addresses)} stay out; their kept copies: {shows}"


def returning(after: Snapshot, decision: str, option: str) -> set[str]:
    back, _ = verdict(after.history, after.entries, decision, option)
    found = loss_ledger(after.history, after.entries)
    return {loss.address for key in back if key[0] == "entries" for loss in found.losses[key]}


def came_back(before: Snapshot, after: Snapshot) -> str:
    lines = []
    for target in sorted(after.entries.keys() - before.entries.keys()):
        removed = target.partition("/")[2] in before.reserved_ids
        if removed and (edits := edited(base_of(after, target))):
            lines.append(f"{target} is back, with what was edited in it: {', '.join(sorted(edits))}")
    return "; ".join(lines)


def switched_stories(before: Snapshot, after: Snapshot) -> list[str]:
    held = {answer.decision: answer.option.text("id") for answer in effective_answers(after)}
    lines = [back] if (back := came_back(before, after)) else []
    for answer in effective_answers(before):
        option = answer.option.text("id")
        if held.get(answer.decision, option) != option and (line := story(left_out(after, answer.decision, option))):
            lines.append(line)
    return lines
