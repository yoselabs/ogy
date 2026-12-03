"""A decision a later one links with `changes`: who changed it, and what is work because of it.

Derived from the link, nothing stored. A decision stands changed by `L` while it has not been answered after `L`'s newest
answer (`L` unanswered: it stands changed); the entries that cite it in `because` are work, as when a reason changes, and the
decision itself is work until a proposal asks it again, so it comes back on its own review card.

Built here: decision software/ontology/decision/changed-by-is-shown.
Built here: decision software/ontology/decision/new-decision-meets-its-neighbours.
"""

from ogy.settle import Answer, Decision, decisions
lazy from ogy.model import Address
lazy from ogy.snapshot import Snapshot

CHANGES = "changes"  # the link field of the settling kind: the answered decisions this one changes


def changed_by(snapshot: Snapshot) -> dict[Address, list[Address]]:
    """Each decision some other decision links with `changes`, with those decisions in address order."""
    found: dict[Address, list[Address]] = {}
    for decision in decisions(snapshot):
        for target in sorted(snapshot.links.forward(decision.address, CHANGES)):
            found.setdefault(target, []).append(decision.address)
    return found


def _unmet(mine: Answer | None, theirs: Answer | None) -> bool:
    """The change is not answered yet: the changed decision has no answer, the changing one none, or the older of the two."""
    return mine is None or theirs is None or mine.at is None or theirs.at is None or theirs.at >= mine.at


def standing(snapshot: Snapshot) -> dict[Address, list[Address]]:
    """The changed decisions whose change no answer has met yet: not answered after the changing decision's newest answer."""
    found = {decision.address: decision for decision in decisions(snapshot)}
    out: dict[Address, list[Address]] = {}
    for address, changers in changed_by(snapshot).items():
        mine = found[address].newest
        live = [c for c in changers if _unmet(mine, found[c].newest)]
        if live:
            out[address] = live
    return out


def work(snapshot: Snapshot) -> list[tuple[str, bool, str]]:
    """(address, is the changed decision itself, note) rows: each entry citing a standing changed decision in `because`, and
    the changed decision itself while no proposal asks it again."""
    because = snapshot.ontology.roles.because
    found: dict[Address, Decision] = {d.address: d for d in decisions(snapshot)}
    rows: list[tuple[str, bool, str]] = []
    for address, changers in sorted(standing(snapshot).items()):
        by = ", ".join(map(str, changers))
        if not found[address].asked_again:
            rows.append((str(address), True, f"changed by {by}: write a proposal on it, so it comes back on its own review card"))
        rows += [
            (str(citing), False, f"cites {address}, changed by {by}: read what changed, then re-cite or rewrite")
            for citing in sorted(snapshot.links.backward(address, because))
        ]
    return rows
