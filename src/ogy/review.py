"""What the owner is asked: a count per area, and what no person has seen yet. Computed from a snapshot.

Built here: decision product/review/decision/confirm-hedged-answers.
Built here: decision product/review/decision/judgement-delegation.
Built here: decision product/capture/decision/prevention-built-first."""

from collections import Counter
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from ogy.followup import open_note
from ogy.model import in_scope
from ogy.pages import pages
from ogy.related import take
from ogy.removed import Item, is_address
from ogy.settle import decisions
from ogy.statement import listed
from ogy.status import MAX_CARDS, Card, Label, Status, agreed_hashes, label, queue, status
from ogy.verdict import NotFoundError
lazy from ogy.model import Address
lazy from ogy.snapshot import Snapshot

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.built import Line


@dataclass(frozen=True)
class Header:
    """One home's (`<layer>/<area>`) standing. Decisions are counted apart from entries:
    `land   6 questions open · 5 answered by you | entries: 0 decided by AI · 6 from docs · 39 from code · 0 decided by you · 0 changed`."""

    area: str
    questions: int
    answered: int
    ai: int
    docs: int
    code: int
    you: int
    changed: int = 0
    entries: dict[str, tuple[str, bool]] = field(default_factory=dict)

    def __str__(self) -> str:
        return (
            f"{self.area}   {self.questions} questions open · {self.answered} answered by you | entries: {self.ai} {Label.AI} · "
            f"{self.docs} {Label.DOCS} · {self.code} {Label.CODE} · {self.you} {Status.BY_YOU} · {self.changed} changed since agreed"
        )


def headers(snapshot: Snapshot) -> list[Header]:
    count: dict[str, Counter[str]] = {}
    entries: dict[str, dict[str, tuple[str, bool]]] = {}
    hashes = agreed_hashes(snapshot)
    for decision in decisions(snapshot):
        count.setdefault(decision.address.home, Counter())["answered" if decision.answers else "question"] += 1
    for address in snapshot.entries:
        if not snapshot.kind_of(address).asked or not snapshot.ontology.carded(snapshot.kind_of(address)):
            continue
        found = count.setdefault(address.home, Counter())
        classified = entries.setdefault(address.home, {})
        match status(snapshot, address, hashes):
            case Status.BY_YOU:
                found["you"] += 1
                classified[str(address)] = ("owner", False)
            case Status.CHANGED:
                found["changed"] += 1
                classified[str(address)] = ("owner", True)
            case Status.NOBODY:
                origin = label(snapshot, address)
                found[str(origin)] += 1
                classified[str(address)] = ({Label.AI: "ai", Label.DOCS: "docs", Label.CODE: "code", Label.WORDS: "owner"}[origin], False)
            case Status.ANSWERED | Status.QUESTION:
                pass  # counted from the decisions above
    return [
        Header(area, n["question"], n["answered"], n[Label.AI], n[Label.DOCS], n[Label.CODE], n["you"], n["changed"], entries.get(area, {}))
        for area, n in sorted(count.items())
    ]


@dataclass(frozen=True)
class Review:
    """The standing of every area, and the cards the owner is asked (at most 7 unless everything is asked for)."""

    headers: list[Header]
    cards: list[Card]
    waiting: int  # the cards the 7 leave out
    round_id: str = ""  # the round `review` saved; `reply --round` names it
    area: str = ""  # the one area asked about; empty for all
    source: str = ""  # `docs` or `code` when the cards are a page of what came from there
    page: int = 0
    pages: int = 0
    title: str = ""  # the page's document section, the terms of an area, or an area
    held: int = 0  # new decisions held out of the round while prevention is unbuilt (`ogy.held`)
    holding: tuple[str, ...] = ()  # the unbuilt rules that hold them


def _headers(snapshot: Snapshot, area: str | None) -> list[Header]:
    return [item for item in headers(snapshot) if in_scope(item.area, area)]


def review(
    snapshot: Snapshot,
    *,
    everything: bool = False,
    area: str | None = None,
    source: str | None = None,
    page: int = 1,
    held: frozenset[Address] = frozenset(),
) -> Review:
    """The cards asked; a decision in `held` is left out of them (`ogy.held`)."""
    if source is not None:
        found = pages(snapshot, source, area)
        if found and not 1 <= page <= len(found):
            msg = f"no page {page} of {source}: there are {len(found)}"
            raise NotFoundError(msg)
        shown = found[page - 1] if found else None
        return Review(
            _headers(snapshot, area),
            list(shown.cards) if shown else [],
            0,
            area=area or "",
            source=source,
            page=page if shown else 0,
            pages=len(found),
            title=shown.title if shown else "",
        )
    cards = [card for card in queue(snapshot, None) if in_scope(card.address.home, area) and card.address not in held]
    shown = cards if everything else take(cards, MAX_CARDS)
    return Review(_headers(snapshot, area), shown, len(cards) - len(shown), area=area or "")


@dataclass(frozen=True)
class Dropped:
    """What no person has seen, and what a person only half said."""

    proposed_no: tuple[Address, ...]  # the AI's proposal in force says no (sets an address to null)
    unexplained: tuple[str, ...]  # removed ids whose `why` is null (older removals; a new one always has a why)
    plain_why: tuple[str, ...] = ()  # removed ids whose `why` is plain words, not the address of a decision
    noted: tuple[Address, ...] = ()  # decisions with an answer that carries a note: the owner's hedge or condition
    delegated: tuple[Address, ...] = ()  # decisions with an answer an agent gave under a delegation: the person may veto it
    stated: tuple[str, ...] = ()  # built lines cleared by a statement (`ogy stamp --seen`), one line each: the owner is shown every one

    def __len__(self) -> int:
        return sum(len(group) for group in (self.proposed_no, self.unexplained, self.plain_why, self.noted, self.delegated, self.stated))


def dropped(snapshot: Snapshot, ledger: list[Item], record: Mapping[str, Line] | None = None) -> Dropped:
    found = decisions(snapshot)
    proposed = [d.address for d in found if (force := d.in_force) and not force.by_answer and None in force.sets.values()]
    noted = [d.address for d in found if open_note(snapshot, d)]  # until a promised follow-up exists (decision note-follow-up)
    delegated = [d.address for d in found if any(a.who == "ai" for a in d.answers)]
    plain = [item.id for item in ledger if item.why is not None and not is_address(item.why)]
    stated = listed(record or {})
    return Dropped(
        tuple(proposed), tuple(item.id for item in ledger if item.why is None), tuple(plain), tuple(noted), tuple(delegated), stated
    )
