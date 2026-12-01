"""What an option that sets an entry to `null` costs: the entries that link to it (or to a part of it) and stay after it, shown
on the review card, on the board and under the put, before the answer. They are the entries `ogy work` lists as said-no work
once the answer is in force; the entry's own parts and the other entries the same option removes are no cost.

Built here: decision product/review/decision/removal-cost-on-card.
"""

lazy from collections.abc import Iterable, Mapping

from ogy.graph import PARENT, incoming
from ogy.settle import decisions, resolve
lazy from ogy.graph import Edge
lazy from ogy.model import Address
lazy from ogy.settle import Decision
lazy from ogy.snapshot import Snapshot

SHOWN = 10  # the addresses a line names; the count is always whole


def _within(address: Address, roots: Iterable[Address]) -> bool:
    """The address is one of the roots or a part (at any depth) of one."""
    roots = set(roots)
    at: Address | None = address
    while at is not None:
        if at in roots:
            return True
        at = at.parent()
    return False


def option_cost(
    snapshot: Snapshot, decision: Decision, sets: Mapping[str, object], back: Mapping[Address, list[Edge]] | None = None
) -> dict[str, list[str]]:
    """Each `sets` key the option sets to null that names an existing entry -> the addresses that link to it and stay, sorted."""
    named = {
        text: found
        for text, given in sets.items()
        if given is None and (found := resolve(snapshot, decision.address, text, decision.address.kind))
    }
    if not named:
        return {}
    back = incoming(snapshot) if back is None else back
    gone = set(named.values())
    cost: dict[str, list[str]] = {}
    for text, root in named.items():
        linkers = {
            edge.address
            for at in snapshot.entries
            if _within(at, [root])
            for edge in back.get(at, [])
            if edge.field != PARENT and not _within(edge.address, gone)
        }
        cost[text] = sorted(str(address) for address in linkers)
    return cost


def phrase(linkers: list[str]) -> str:
    """`nothing links to it`, or `2 entries link to it: a, b` (at most `SHOWN` named)."""
    if not linkers:
        return "nothing links to it"
    more = f" and {len(linkers) - SHOWN} more" if len(linkers) > SHOWN else ""
    many = "entries link" if len(linkers) > 1 else "entry links"
    return f"{len(linkers)} {many} to it: {', '.join(linkers[:SHOWN])}{more}"


def lines(snapshot: Snapshot, written: Iterable[str]) -> list[str]:
    """Under a write: for each option of a written decision that removes an existing entry something links to, what does (the
    card says "nothing links to it" too; a write stays quiet about it)."""
    wanted = set(written)
    found: list[str] = []
    for decision in decisions(snapshot):
        if str(decision.address) not in wanted:
            continue
        for key, sets in sorted(decision.options.items()):
            for text, linkers in option_cost(snapshot, decision, sets).items():
                if not linkers:
                    continue
                found.append(f"  removes (option {key}): {text}: {phrase(linkers)}")
    return found
