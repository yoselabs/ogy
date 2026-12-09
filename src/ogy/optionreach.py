"""What choosing an option reaches, beside what it removes (`ogy.removalcost`): the entries that read an entry the option only
rewords, and the decisions that cite the decision with `because`. Both come from the links `ogy impact` follows; the review card
prints them before the answer.

Built here: decision product/review/decision/removal-cost-on-card, answered whole-reach.
"""

lazy from collections.abc import Mapping

from ogy.removalcost import back_links, within
from ogy.settle import resolve
lazy from ogy.model import Address
lazy from ogy.settle import Decision
lazy from ogy.snapshot import Snapshot

SHOWN = 3  # the addresses a line names; the count is always whole


def _named(addresses: list[str]) -> str:
    more = f" and {len(addresses) - SHOWN} more" if len(addresses) > SHOWN else ""
    return f"{', '.join(addresses[:SHOWN])}{more}"


def readers(
    snapshot: Snapshot, decision: Decision, sets: Mapping[str, object], back: Mapping[Address, set[Address]] | None = None
) -> list[str]:
    """The entries that link to an entry the option rewords (sets to fields, not to null), without the decision's own parts and
    the entries the option sets itself, sorted."""
    reworded = [
        found
        for text, given in sets.items()
        if isinstance(given, dict) and (found := resolve(snapshot, decision.address, text, decision.address.kind))
    ]
    if not reworded:
        return []
    back = back_links(snapshot) if back is None else back
    own = [decision.address, *reworded]
    found = {
        linker
        for root in reworded
        for at in snapshot.entries
        if within(at, [root])
        for linker in back.get(at, ())
        if not within(linker, own)
    }
    return sorted(map(str, found))


def reads_line(readers_of: list[str]) -> str:
    """`reads: 2 entries read what this rewords: a, b`; empty when none does."""
    if not readers_of:
        return ""
    many = "entries read" if len(readers_of) > 1 else "entry reads"
    return f"reads: {len(readers_of)} {many} what this rewords: {_named(readers_of)}"


def rests_line(snapshot: Snapshot, decision: Decision) -> str:
    """`rests on this: 2 decisions cite it with because: a, b`; empty when no other decision does."""
    citing = sorted(
        str(source)
        for source in snapshot.links.backward(decision.address, "because")
        if source.kind == decision.address.kind and not within(source, [decision.address])
    )
    if not citing:
        return ""
    many = "decisions cite" if len(citing) > 1 else "decision cites"
    return f"rests on this: {len(citing)} {many} it with because: {_named(citing)}"
