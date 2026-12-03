"""What a review card asked again says about its cause: the decided line of each later answered decision that links it with
`changes`, printed beside the new option; with no such link it reads as a new choice that changes the owner's answer. Until a kind
declares the `changes` link, nothing is printed and the card reads as it did.

Built here: decision product/review/decision/re-ask-card-names-its-cause."""

from typing import TYPE_CHECKING

from ogy.levels import CHANGES
from ogy.settle import decided_line, decisions

if TYPE_CHECKING:
    from ogy.settle import Decision
    from ogy.snapshot import Snapshot

NEW_CHOICE = "A new choice: no later answer links it with `changes`, so a yes changes the answer you gave."


def changes_built(snapshot: Snapshot) -> bool:
    return any(CHANGES in snapshot.ontology.specs(kind) for kind in snapshot.ontology.kinds.values())


def cause(snapshot: Snapshot, decision: Decision) -> tuple[str, ...]:
    """The lines of an asked-again card that name why it is asked: empty while the `changes` link is not built."""
    if not changes_built(snapshot):
        return ()
    newest = decision.newest
    later = [
        found
        for found in decisions(snapshot)
        if found.answers
        and decision.address in snapshot.links.forward(found.address, CHANGES)
        and (answer := found.newest) is not None
        and answer.at is not None
        and newest is not None
        and newest.at is not None
        and answer.at > newest.at
    ]
    lines = [f"Follows {found.address}: {decided_line(snapshot, found.address) or 'answered, its line not written'}" for found in later]
    return tuple(lines) or (NEW_CHOICE,)
