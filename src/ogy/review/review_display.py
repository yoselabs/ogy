"""Immutable rendered cards and their single pure receipt builder."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

from ogy.check.readiness import exact
from ogy.events.receipt_records import card_fingerprint, receipt_meaning

if TYPE_CHECKING:
    from ogy.entries.model import Record, Value


@dataclass(frozen=True)
class ReviewCard:
    """One already rendered card; later candidate mutations cannot change its display."""

    identity: str
    lines: tuple[str, ...]
    targets: tuple[tuple[str, str | None], ...]
    effects: tuple[tuple[str, str], ...]
    authority: Record
    area_members: Record | None = None

    def __post_init__(self) -> None:
        """Escape authored line separators at the one boundary shared by every display field."""
        object.__setattr__(self, "lines", tuple(exact(line, line=True) for line in self.lines))


@dataclass(frozen=True)
class ReviewDisplay:
    """The exact ordered display to fingerprint and re-render under the answer writer lock."""

    header: str
    cards: tuple[ReviewCard, ...]
    history_backed: bool = True

    def render(self) -> str:
        return self.header + "".join(f"{index}. " + "\n".join(card.lines) + "\n" for index, card in enumerate(self.cards, 1))

    @property
    def fingerprint(self) -> str:
        return cast("str", build_receipt(self)["meaning"])

    @property
    def card_fingerprints(self) -> dict[str, str]:
        return {card.identity: card_fingerprint(self.header, card.identity, list(card.lines)) for card in self.cards}


def build_receipt(display: ReviewDisplay) -> dict[str, Value]:
    """Derive all receipt members and retained content from one history-backed display."""
    if not display.history_backed:
        message = "receipt displays require durable history, not isolated checking overrides or hypothetical views"
        raise ValueError(message)
    targets: dict[str, Value] = {}
    effects: dict[str, Value] = {}
    authority: dict[str, Value] = {}
    cards: list[Value] = []
    identities: list[Value] = []
    for card in display.cards:
        identities.append(card.identity)
        retained: dict[str, Value] = {"id": card.identity, "lines": list(card.lines), "targets": [target for target, _ in card.targets]}
        if card.area_members is not None and card.area_members.data:
            retained["area_members"] = card.area_members.data
        cards.append(retained)
        for target, ref in card.targets:
            if target in targets and targets[target] != ref:
                message = f"inconsistent displayed baseline: {target}"
                raise ValueError(message)
            targets[target] = ref
        effects.update(card.effects)
        authority[card.identity] = card.authority.data
    receipt: dict[str, Value] = {
        "cards": identities,
        "targets": targets,
        "effects": effects,
        "authority": authority,
        "display": {"header": display.header, "cards": cards},
    }
    receipt["meaning"] = receipt_meaning(receipt)
    return receipt
