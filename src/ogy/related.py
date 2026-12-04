"""Related review cards sit together. Two waiting decisions are related when their options set the same entry and one of them links
the other with `changes` or `because`, or when both cite one entry other than a principle in `because`; an address named only in
text does not relate them. Related decisions form a group (the pairs chained), printed next to each other in a round, each card
saying "decide with Q<n>".

Built here: decision product/review/decision/related-cards-side-by-side."""

from itertools import combinations
from typing import TYPE_CHECKING, Protocol

from ogy.levels import CHANGES
from ogy.settle import decisions

if TYPE_CHECKING:
    from collections.abc import Callable

    from ogy.model import Address
    from ogy.settle import Decision
    from ogy.snapshot import Snapshot


class _Placed(Protocol):
    """What `arrange` reads of a card: its address and kind."""

    @property
    def kind(self) -> str: ...
    @property
    def address(self) -> Address: ...


class _Grouped(Protocol):
    """What `take` reads of a card: where it stands and who sits with it."""

    @property
    def address(self) -> object: ...
    @property
    def related(self) -> tuple[object, ...]: ...


def _sets(decision: Decision) -> set[str]:
    return {address for sets in decision.sets_all() for address in sets}


def _cited(snapshot: Snapshot, decision: Decision) -> set[Address]:
    """The entries `because` names that are no principle."""
    named = snapshot.links.forward(decision.address, snapshot.ontology.roles.because)
    return {found for found in named if snapshot.kind_of(found).printed_first is None}


def related_pair(snapshot: Snapshot, first: Decision, second: Decision) -> bool:
    """The definition of the rule, for two waiting decisions."""
    because = snapshot.ontology.roles.because
    if _cited(snapshot, first) & _cited(snapshot, second):
        return True
    linked = any(
        other.address in snapshot.links.forward(one.address, field)
        for one, other in ((first, second), (second, first))
        for field in (CHANGES, because)
    )
    return linked and bool(_sets(first) & _sets(second))


def groups(snapshot: Snapshot, waiting: list[Decision]) -> list[list[Address]]:
    """The connected groups of related waiting decisions, each in the order of `waiting`; a decision with none is no group."""
    parent = {item.address: item.address for item in waiting}

    def root(address: Address) -> Address:
        while parent[address] != address:
            address = parent[address]
        return address

    for first, second in combinations(waiting, 2):
        if related_pair(snapshot, first, second):
            parent[root(first.address)] = root(second.address)
    found: dict[Address, list[Address]] = {}
    for item in waiting:
        found.setdefault(root(item.address), []).append(item.address)
    return [members for members in found.values() if len(members) > 1]


def arrange[C: _Placed](snapshot: Snapshot, cards: list[C], relate: Callable[[C, tuple[Address, ...]], C]) -> list[C]:
    """The question cards with each group together, where its first member stood, each card naming the others of its group."""
    waiting = [found for found in decisions(snapshot) if not found.answers]
    by_address = {card.address: card for card in cards if card.kind == "question"}
    together = [[a for a in members if a in by_address] for members in groups(snapshot, [d for d in waiting if d.address in by_address])]
    member_of = {address: members for members in together for address in members}
    placed: set[Address] = set()
    ordered: list[C] = []
    for card in cards:
        members = member_of.get(card.address)
        if members is None:
            ordered.append(card)
        elif card.address not in placed:
            placed.update(members)
            ordered += [relate(by_address[a], tuple(b for b in members if b != a)) for a in members]
    return ordered


def take[C: _Grouped](cards: list[C], limit: int | None) -> list[C]:
    """The first `limit` cards, never cutting a group in two unless the group starts the round."""
    if limit is None or len(cards) <= limit:
        return cards
    cut = limit
    while cut > 0 and cards[cut].address in cards[cut - 1].related:
        cut -= 1
    return cards[: cut or limit]
