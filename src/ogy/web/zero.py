"""The board of a knowledge base that holds only the person's first sentence: what was heard, what waits, and the starter card
the board opens on instead of a page of zero counts.

Built here: decision product/inspection/decision/board-at-zero."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.model import Address
from ogy.removal import starters
from ogy.settle import decisions, settles
from ogy.status import Status, status

if TYPE_CHECKING:
    from ogy.inspect import Document
    from ogy.snapshot import Snapshot

# The actor kind has no flag of its own in the ontology; the person and the starters' actors are written before any sentence.
ACTOR = "actor"


def _plural(count: int, word: str) -> str:
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def at_zero(snapshot: Snapshot) -> Document | None:
    """The start of the board when nothing is answered yet and every entry is either set up before the first sentence (an area,
    an actor, a term, a principle) or set by a starter card's options: `heard` counts the cards that heard a sentence,
    `questions` the decisions waiting, `open` the first heard card and `line` the sentence the board shows. None otherwise."""
    found = decisions(snapshot)
    if any(decision.answers for decision in found):
        return None
    heard = [decision for decision in found if decision.heard]
    if not heard:
        return None
    ontology = snapshot.ontology
    before = {kind.kind for kind in (ontology.area_kind(), ontology.glossary_kind(), ontology.printed_kind()) if kind} | {ACTOR}
    settling = ontology.settling_kind()
    set_up = starters(ontology)
    set_by: set[str] = set()
    for decision in found:
        fields, absent = settles(decision)
        set_by |= fields.keys() | absent
    for address in snapshot.entries:
        entry = Address(address.layer, address.area, address.path[:1])  # a part stands with its entry
        if entry.kind in before or (settling and entry.kind == settling.kind) or entry in set_up or str(entry) in set_by:
            continue
        return None
    waiting = sum(status(snapshot, decision.address) is Status.QUESTION for decision in found)
    return {
        "heard": len(heard),
        "questions": waiting,
        "open": str(heard[0].address),
        "line": f"Heard: {_plural(len(heard), 'sentence')}. {_plural(waiting, 'question')} for you",
    }
