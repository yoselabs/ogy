"""What each reply takes from a review round: one table of signal to level of yes.

A review card carries signals (a sentence decided by AI, a "You said" reading, a kind that is agreed only by its own card, a card asked
again, a structural signal). Each signal is one row of `SIGNALS` with the lowest level of yes that may take the card; a card's level
is its highest signal. A new signal is a row here, never a new branch in `ogy.reply` or `ogy.render`.

Built here: decision product/review/decision/bulk-reply-one-table.
Built here: decision product/review/decision/signal-cards-asked-alone."""

from dataclasses import dataclass
from enum import IntEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from ogy.model import Address
    from ogy.settle import Decision
    from ogy.snapshot import Snapshot


class Level(IntEnum):
    """What reaches a card: a bare `yes` (BARE), `yes all` (ALL), the card's own `yes 1` / `yes Q2` (OWN), its own letter (LETTER)."""

    BARE = 0
    ALL = 1
    OWN = 2
    LETTER = 3


@dataclass(frozen=True)
class Signal:
    level: Level
    says: str  # what a refusal says, and what the card prints first when the signal is structural
    structural: bool = False  # a signal of the decision's structure (product/review/rule/signal-card-needs-its-own-yes)


SIGNALS: dict[str, Signal] = {
    "ai-sentence": Signal(Level.ALL, "a sentence decided by AI, with nothing you said behind it"),
    "reading": Signal(Level.ALL, "a reading of your words"),
    "own-card": Signal(Level.OWN, "its kind is agreed only by its own card"),
    "asked-again": Signal(Level.LETTER, "asked again: your answer stays in force until you choose a letter"),
    "changes": Signal(Level.OWN, "it links an answered decision with `changes`: it changes an answer you gave", structural=True),
}

CHANGES = "changes"  # the link field of the later decision to the answered one it changes (software/ontology/decision/changed-by-is-shown)


def level(signals: Iterable[str]) -> Level:
    return max((SIGNALS[name].level for name in signals if name in SIGNALS), default=Level.BARE)


def first_line(signals: Iterable[str]) -> str:
    """The line a card prints first when a structural signal fired, else an empty string."""
    found = [SIGNALS[name].says for name in signals if name in SIGNALS and SIGNALS[name].structural]
    return f"Signal, asked alone by its own yes (never yes all): {'; '.join(found)}" if found else ""


def why_not(address: str, signals: Iterable[str], reach: Level, label: str) -> str | None:
    """Why a reply of this reach leaves the card, in words; None when it takes it."""
    found = [name for name in signals if name in SIGNALS and SIGNALS[name].level > reach]
    if not found:
        return None
    top = max(SIGNALS[name].level for name in found)
    asks = {Level.ALL: "yes all", Level.OWN: f"its own yes (yes {label})", Level.LETTER: f"its own letter ({label} a)"}[top]
    return f"{address} needs {asks}: {'; '.join(SIGNALS[name].says for name in found)}"


def entry_signals(snapshot: Snapshot, address: Address, *, ai: bool) -> tuple[str, ...]:
    return (*(["ai-sentence"] if ai else []), *(["own-card"] if snapshot.kind_of(address).own_card else []))


def decision_signals(snapshot: Snapshot, decision: Decision, *, again: bool, reading: bool) -> tuple[str, ...]:
    """The signals of a decision card: the kind it is, and the structural ones read from its links."""
    changes = bool(snapshot.links.forward(decision.address, CHANGES)) and not decision.answers
    return (*(["asked-again"] if again else []), *(["reading"] if reading else []), *(["changes"] if changes else []))
