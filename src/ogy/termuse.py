"""Where a term is used, computed from the sentences of the knowledge base, never stored on the term and never read from code
(decision product/language/decision/term-sources, answered computed): the entries whose sentences say its word, read by the
matcher of the word limit (`ogy.fieldwords.uses`: plurals count, a backticked span is code).

A term that no sentence uses is work (rule product/language/rule/term-use-is-computed).

Built here: decision product/language/decision/term-sources.
"""

from ogy.fieldwords import tokens, uses
from ogy.prose import sentences
from ogy.terms import role
lazy from ogy.model import Address
lazy from ogy.snapshot import Snapshot

UNUSED = "unused term"


def all_users(snapshot: Snapshot) -> dict[Address, list[Address]]:
    """Each term -> the entries whose sentences say its word (the term itself left out)."""
    named, kind = role(snapshot), snapshot.ontology.glossary_kind()
    if named is None or kind is None:
        return {}
    words = {
        address: tuple((entry.text(named[0].word) or "").lower().split())
        for address, entry in snapshot.entries.items()
        if address.kind == kind.kind
    }
    said: dict[Address, list[str]] = {}
    for item in sentences(snapshot):
        said.setdefault(item.address, []).extend([*tokens(item.text), "\n"])  # no phrase runs across two sentences
    held = {at: set(found) for at, found in said.items()}
    return {
        term: [at for at, found in said.items() if at != term and _may(held[at], phrase) and uses(found, phrase)]
        for term, phrase in sorted(words.items())
    }


def _may(held: set[str], phrase: tuple[str, ...]) -> bool:
    """A cheap first test: the text holds the phrase's first word or its plural."""
    return bool(phrase) and bool(held & {phrase[0], f"{phrase[0]}s", f"{phrase[0]}es"})


def users(snapshot: Snapshot, address: Address) -> list[Address]:
    """The entries whose sentences say the word of the term at `address`; empty for an entry of another kind."""
    return all_users(snapshot).get(address, [])


def unused_terms(snapshot: Snapshot) -> list[tuple[str, str, str]]:
    """A term whose word no sentence of the knowledge base says: no area uses it. Work, as an enum or a quantity nothing links
    to is."""
    return [
        (str(term), UNUSED, "no sentence of the knowledge base says its word: use it, or remove the term")
        for term, found in all_users(snapshot).items()
        if not found
    ]
