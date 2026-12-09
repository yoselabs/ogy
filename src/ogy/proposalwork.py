"""A proposed decision owes its entries before the owner answers: one whose options set nothing, and that nothing cites, is the
agent's work until it sets its entries or a kind file, an entry or code cites why none; one whose text holds a number with a unit
is work until the number lives in an entry an option sets (a quantity), never in the question. Only while proposed: an answered
decision that sets nothing is `uncited` work (`ogy.citations`), and an answer is never rewritten.

Built here: decision software/cli/decision/proposal-sets-nothing.
Built here: decision software/ontology/decision/note-facts-and-record-facts, answered record-or-note. The number reads the title, question,
label and decided line, never a context or a `why`.
"""

import re
lazy from collections.abc import Collection, Iterable

from ogy.citations import cited
from ogy.prose import noted_fields
from ogy.settle import Decision, decisions
lazy from ogy.snapshot import Snapshot

SETS_NOTHING = "sets nothing"
NUMBER = "number in text"
# The common units: a share, a time, a size on screen or disk, a length of text, money.
UNITS = re.compile(
    r"%|ms|s|sec|seconds?|min|minutes?|h|hours?|days?|weeks?|months?|years?|px|pt|r?em|k?b|[mgt]b|bytes?|words?|tokens?|lines?"
    r"|chars?|characters?|eur|usd|gbp"
)
_SPAN = re.compile(r"`[^`]*`|\b\d{4}-\d\d-\d\d(?:[T ][\d:.+-]+)?\b|\b[0-9a-f]{7,40}\b")
_NUMBER = re.compile(r"(?<![\w.:/#-])(\d+(?:[.,]\d+)?)\s?(%|[A-Za-z]+\b)")
_STAMPS = frozenset({"chose", "at", "decided_of"})  # ogy's or a link, never a sentence a person reads


def units(snapshot: Snapshot) -> frozenset[str]:
    """The unit of every entry that names one (a quantity's `unit`); `UNITS` holds the common ones."""
    return frozenset(text.lower() for entry in snapshot.entries.values() if (text := entry.text("unit")))


def numbers(text: str, known: frozenset[str] = frozenset()) -> list[str]:
    """Each number with a unit (`UNITS`, or one of `known`) in a sentence, as written: outside backticks, dates and hashes."""
    found = _NUMBER.finditer(_SPAN.sub(" ", text))
    return [match.group(0) for match in found if UNITS.fullmatch(unit := match.group(2).lower()) or unit in known]


def _texts(snapshot: Snapshot, decision: Decision) -> Iterable[str]:
    read = noted_fields(snapshot)
    names = decision.names
    parts = [decision.address, *(decision.address.part(names.option, key) for key in decision.options)]
    parts += [decision.proposal.address] if decision.proposal else []
    for address in parts:
        entry = snapshot.entries.get(address)
        for name, value in entry.fields.items() if entry else ():
            if isinstance(value, str) and name in read and name not in _STAMPS:
                yield value


def owed(snapshot: Snapshot, code: Collection[str]) -> list[tuple[str, str, str]]:
    """(decision, status, note) for every proposed decision that sets nothing and is cited by nothing, or holds a number with a
    unit in its text (`code`: the decisions the source files cite)."""
    named, known = cited(snapshot, code), units(snapshot)
    found: list[tuple[str, str, str]] = []
    for decision in decisions(snapshot):
        force = decision.in_force
        if force is not None and force.by_answer:
            continue
        text = str(decision.address)
        if decision.options and not any(decision.options.values()) and text not in named:
            note = "its options set nothing: set the entries each one changes (a rule, a quantity, a setting), or cite why none"
            found.append((text, SETS_NOTHING, note))
        if held := sorted({number for value in _texts(snapshot, decision) for number in numbers(value, known)}):
            note = f"{', '.join(held)}: a number with a unit is a quantity its options set, not text"
            found.append((text, NUMBER, note))
    return found
