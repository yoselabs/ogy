"""A word still proposed blocks the live entry that uses it, until the owner answers the decision that proposes it.

A term is proposed while a decision its `because` cites has no answer in force (a pending answer activates nothing). A use is
a typed reference to the term (a read, a write, a move state, an event source) from an entry that is neither a decision nor itself
proposed: a decision may cite what it asks about, and a proposal may cite a proposal.
`put` refuses a new use (R1); `check` hints at each."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

from ogy.effective.assignments import effective_answers
from ogy.effective.links import Finding, walked
from ogy.entries.model import KINDS
from ogy.entries.rules import Rule

if TYPE_CHECKING:
    from ogy.entries.batch import BatchMember
    from ogy.storage.snapshot import Snapshot

NOT_USES = {"reason", "area", "patch"}


class Use(NamedTuple):
    user: str
    term: str
    decision: str


def waiting_on(snapshot: Snapshot, answered: set[str]) -> dict[str, str]:
    """Entry address -> the first unanswered decision its `because` cites, for every entry that is still proposed."""
    result: dict[str, str] = {}
    for address, entry in snapshot.entries.items():
        if entry.text("kind") == "decision":
            continue
        for reason in entry.strings("because"):
            if reason.startswith("decision/") and reason in snapshot.entries and reason not in answered:
                result[address] = reason
                break
    return result


def proposed_word_uses(snapshot: Snapshot) -> set[Use]:
    """Every live use of a proposed term: (user, term, the decision to answer)."""
    answered = {answer.decision for answer in effective_answers(snapshot)}
    waiting = waiting_on(snapshot, answered)
    uses = set()
    for address, entry in snapshot.entries.items():
        kind = entry.text("kind")
        if kind not in KINDS or kind == "decision" or address in waiting:
            continue
        for _subject, link in walked(snapshot, entry, kind, address, address):
            term = link.target.partition("#")[0]
            if link.role not in NOT_USES and term != address and term.startswith("term/") and term in waiting:
                uses.add(Use(address, term, waiting[term]))
    return uses


def message(use: Use) -> str:
    return f"uses {use.term}, still proposed; the owner answers {use.decision} first (`ogy review`), then use it"


def check_proposed_words(snapshot: Snapshot) -> list[Finding]:
    return [
        Finding(Rule.PROPOSED_WORD_IN_USE, use.user, message(use), addresses=(use.term, use.decision), snapshot=snapshot.context)
        for use in sorted(proposed_word_uses(snapshot))
    ]


def refuse_proposed_words(source: Snapshot, candidate: Snapshot, members: tuple[BatchMember, ...]) -> list[Finding]:
    """R1 for a use the batch adds: a use already in the source and left as it was is not the batch's write."""
    touched = {member.address for member in members if member.operation in {"create", "patch"}}
    before = proposed_word_uses(source)
    return [
        Finding(Rule.PROPOSED_WORD_USE, use.user, message(use), addresses=(use.term, use.decision), snapshot=candidate.context)
        for use in sorted(proposed_word_uses(candidate) - before)
        if use.user in touched or use.term in touched
    ]
