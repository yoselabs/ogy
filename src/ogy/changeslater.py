"""A put that adds a `changes` link is refused when the linking decision's newest answer is older than the linked decision's
answer in force; a linking decision with no answer passes, and the link is not checked again later (it is checked only for the
links a put adds, never for those the base already holds).

Built here: decision software/writes/decision/re-ask-cites-a-later-answer.
"""

from ogy.changed import CHANGES
from ogy.settle import decisions
lazy from ogy.model import Address
lazy from ogy.snapshot import Snapshot


def refused(before: Snapshot, after: Snapshot, written: list[Address]) -> list[str]:
    """Why each added `changes` link of a written decision is refused: its decision was answered before the answer in force."""
    found = {decision.address: decision for decision in decisions(after)}
    problems: list[str] = []
    for address in written:
        if address not in found or (mine := found[address].newest) is None or mine.at is None:
            continue
        old = before.links.forward(address, CHANGES) if address in before.entries else set()
        for target in sorted(after.links.forward(address, CHANGES) - old):
            theirs = found[target].newest if target in found else None
            if theirs is not None and theirs.at is not None and mine.at < theirs.at:
                problems.append(
                    f"{address} changes {target}, answered {theirs.at.isoformat()}, after its own newest answer "
                    f"({mine.at.isoformat()}): a decision cannot change what a later answer decided; "
                    "ask it again, or link the decision answered later"
                )
    return problems
