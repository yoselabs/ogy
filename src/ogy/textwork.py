"""Gaps in the sentences of the knowledge base. A write that adds one of the first three is refused, and those that stand are
work: an avoided word in any sentence field, plurals included; a hyphenated id named bare and an address that resolves to
nothing (`ogy.textrefs`). Three more are only work: a number with a unit that no quantity owns, three members of a closed list
with no link to it, and a bare word two terms share. A recorded answer (`said`, `note`) is refused at its write and is never
work: no agent rewrites it.

Built here: decision software/writes/decision/avoided-words-everywhere.
Built here: decision software/checks/decision/numbers-in-any-text.
Built here: decision software/writes/decision/lists-in-text-link.
Built here: decision product/language/decision/word-senses.
"""

import re
from dataclasses import dataclass
lazy from collections.abc import Collection, Iterator, Mapping

from ogy import textrefs
from ogy.fieldwords import same
from ogy.graph import links_of
from ogy.kinds import FieldType
from ogy.model import Address, Finding, Problem, link_values
from ogy.prose import TICKS, Text, named_in_text, plain, sentences
from ogy.terms import glossary_homes, role, terms
lazy from ogy.snapshot import Snapshot

_WORD = re.compile(r"[a-z0-9]+")
_MEMBER = re.compile(r"[a-z0-9][a-z0-9_-]*")
_SKIP = re.compile(r"\b20\d\d-\d\d-\d\d(?:T[\d:+]+)?\b|\b[0-9a-f]{7,40}\b|\b[A-Za-z]\d+\b")  # dates, hashes, names such as v5
_NUMBER = re.compile(r"(?<![\w.:/#<+-])(\d+(?:\.\d+)?)\s?(%|[A-Za-z]+\b)")
UNITS = frozenset({"ms", "px", "pt", "em", "kb", "mb", "gb", "k", "eur", "usd", "min", "h"})
_NOT_UNITS = frozenset({"is", "was", "has", "does", "this", "its", "as", "us", "yes", "less", "plus", "thus", "unless", "across"})
SHARE = 3  # a word of fewer letters (of, by) is no word two terms share
LEAST = 3  # members of one closed list a sentence names before it links the list
REFUSED = frozenset({"avoided word", textrefs.BARE, textrefs.DANGLING})


@dataclass(frozen=True)
class Gap:
    """One gap in one sentence: the rule it breaks (its work status) and what is wrong."""

    rule: str
    text: Text
    detail: str


def _avoided(snapshot: Snapshot) -> Iterator[Gap]:
    """An avoided word, the last word also in its plural, in any sentence field; a backticked span is code and not read."""
    named = role(snapshot)
    if named is None:
        return
    glossary = named[0]
    avoided = [
        (item, entry.text(glossary.word), _WORD.findall(item.lower()))
        for entry in terms(snapshot)
        for item in link_values(entry.fields.get(glossary.avoid))
    ]
    for text in sentences(snapshot):
        words = _WORD.findall(plain(text.text).lower())
        held = set(words)
        for item, word, phrase in avoided:
            plural = not item.startswith("?")  # a marker such as ?open is a token, never a noun with a plural
            first = {phrase[0], f"{phrase[0]}s", f"{phrase[0]}es"} if plural and len(phrase) == 1 else {phrase[0]} if phrase else set()
            if first & held and any(_starts(words, at, phrase, plural=plural) for at in range(len(words) - len(phrase) + 1)):
                yield Gap("avoided word", text, f"{text.field} uses {item!r}, a word the term {word} avoids")


def _starts(words: list[str], at: int, phrase: list[str], *, plural: bool = True) -> bool:
    window = words[at : at + len(phrase)]
    last = same(window[-1], phrase[-1]) if plural else window[-1] == phrase[-1]
    return len(window) == len(phrase) and window[:-1] == phrase[:-1] and last


def _kinds(snapshot: Snapshot, kind_of: FieldType) -> dict[str, str]:
    """Each kind with a required field of the type -> that field: a number (a quantity), or texts (a closed list, an enum)."""
    found: dict[str, str] = {}
    for kind in snapshot.ontology.kinds.values():
        name = next((name for name, spec in kind.fields.items() if spec.type is kind_of and spec.required), None)
        found |= {kind.kind: name} if name else {}
    return found


def _limits(snapshot: Snapshot) -> frozenset[int]:
    """The word limits the kind files own: `under 25 words` is the kind file's, not a number of the text."""
    ontology = snapshot.ontology
    specs = [spec for kind in ontology.kinds.values() for spec in ontology.specs(kind).values()]
    found = {n for spec in specs for n in (spec.words, spec.words_on_write) if n}
    named = role(snapshot)
    return frozenset(found | ({named[0].words} if named else set()))


def _unit(word: str) -> bool:
    low = word.lower()
    return word == "%" or low in UNITS or (len(low) > 2 and low.endswith("s") and low not in _NOT_UNITS)


def _owned(snapshot: Snapshot, address: Address, text: Mapping[Address, list[Address]], numbers: Mapping[str, str]) -> set[float]:
    """The values of the quantities the entry, or an entry it is part of, links to in a field, names by address in text, or
    sets (an option: the value it gives)."""
    kind = snapshot.ontology.settling_kind()
    sets = kind.settling.sets if kind and kind.settling else ""
    found: set[float] = set()
    for at in (at for at in _lineage(address) if at in snapshot.entries):
        given = snapshot.entries[at].fields.get(sets)
        values = [given.get(target) for target in given] if isinstance(given, Mapping) else []
        targets = [edge.address for edge in links_of(snapshot, at)] + text.get(at, [])
        values += [snapshot.entries[target].fields for target in targets if target.kind in numbers]
        found |= {float(v) for item in values if isinstance(item, Mapping) for v in item.values() if isinstance(v, int | float)}
    return found


def _numbers(snapshot: Snapshot, text: Mapping[Address, list[Address]]) -> Iterator[Gap]:
    """A number with a unit in a sentence (says, label, question) or a `decided` line, that no linked quantity holds and that is
    no word limit a kind file owns; `context` and `why` hold measurements and are not read."""
    kind = snapshot.ontology.settling_kind()
    decided = kind.settling.decided if kind and kind.settling else None
    names = frozenset({k.sentence for k in snapshot.ontology.kinds.values() if k.sentence} | ({decided} if decided else set()))
    numbers, limits = _kinds(snapshot, FieldType.NUMBER), _limits(snapshot)
    for item in sentences(snapshot, names):
        for match in _NUMBER.finditer(_SKIP.sub(" ", plain(item.text))):
            value, unit = float(match.group(1)), match.group(2)
            if not _unit(unit) or (unit.lower().startswith("word") and value in limits):
                continue
            if value not in _owned(snapshot, item.address, text, numbers):
                yield Gap("number in text", item, f"{item.field} holds {match.group(0)}: link the quantity that owns it, or put one")


def _lists(snapshot: Snapshot, text: Mapping[Address, list[Address]]) -> Iterator[Gap]:
    """A sentence naming `LEAST` members of one closed list: an entry of a kind with a required texts field (an enum), linked
    by its backticked address; or a kind file's enum field, linked as `<kind>.<field>`."""
    lists: list[tuple[str, frozenset[str]]] = []
    for kind_name, field in _kinds(snapshot, FieldType.TEXTS).items():
        lists += [(str(a), frozenset(link_values(e.fields.get(field)))) for a, e in snapshot.entries.items() if a.kind == kind_name]
    kinds = snapshot.ontology.kinds.values()
    lists += [(f"{k.kind}.{name}", frozenset(spec.of)) for k in kinds for name, spec in k.fields.items() if spec.of]
    for item in sentences(snapshot):
        if item.recorded:
            continue
        words = set(_MEMBER.findall(item.text.lower()))
        ticked = set(TICKS.findall(item.text))
        linked = {str(target) for at in _lineage(item.address) for target in text.get(at, [])}
        linked |= {str(edge.address) for at in _lineage(item.address) if at in snapshot.entries for edge in links_of(snapshot, at)}
        for owner, members in lists:
            hit = sorted(members & words)
            if len(hit) >= LEAST and owner not in linked and owner not in ticked:
                yield Gap("list in text", item, f"{item.field} names {', '.join(hit)} of {owner}: link it (`{owner}`)")


def _lineage(address: Address) -> Iterator[Address]:
    at: Address | None = address
    while at is not None:
        yield at
        at = at.parent()


def senses(snapshot: Snapshot, home: str) -> dict[str, list[str]]:
    """Each head word (the last) two terms the area reads share (`card` in board card and review card), with those terms'
    words; a shared first word (`review` in review card and review round) only narrows, and a one-word term does not count."""
    named = role(snapshot)
    if named is None:
        return {}
    layers = snapshot.ontology.layers
    homes = set(glossary_homes(snapshot, home if home.split("/", maxsplit=1)[0] in layers else f"{layers[0]}/{snapshot.ontology.shared}"))
    words = sorted({w for e in terms(snapshot) if e.address.home in homes and (w := (e.text(named[0].word) or "").lower())})
    found: dict[str, list[str]] = {}
    for word in words:
        if len(parts := word.split()) > 1 and len(parts[-1]) >= SHARE:
            found.setdefault(parts[-1], []).append(word)
    return {part: sorted(owners) for part, owners in found.items() if len(owners) > 1}


def _bare(snapshot: Snapshot) -> Iterator[Gap]:
    """A word two terms share, said in an area that reads both, outside either term."""
    cache: dict[str, dict[str, list[str]]] = {}
    for item in sentences(snapshot):
        if item.address.home not in cache:
            cache[item.address.home] = senses(snapshot, item.address.home)
        shared = cache[item.address.home]
        if not shared or item.recorded:
            continue
        words = _WORD.findall(plain(item.text).lower())
        phrases = [term.split() for owners in shared.values() for term in owners]
        covered = {at + i for phrase in phrases for at in range(len(words)) if _starts(words, at, phrase) for i in range(len(phrase))}
        for at, token in enumerate(words):
            part = next((part for part in shared if same(token, part)), None)
            if part is not None and at not in covered:
                yield Gap("bare word", item, f"{item.field} says {part!r} bare: say {' or '.join(shared[part])}")


def gaps(snapshot: Snapshot, gone: Collection[str], *, refused_only: bool = False) -> list[Gap]:
    """Every gap (only those a write refuses, when asked); `gone`: the addresses the removed ledgers record."""
    found = [Gap(textrefs.BARE, item, f"{item.field} names {key} bare: write {to}") for item, key, to in textrefs.bare(snapshot)]
    found += [
        Gap(textrefs.DANGLING, item, f"{item.field} names {token}, which is no entry, live or removed")
        for item, token in textrefs.dangling(snapshot, gone)
    ]
    found += _avoided(snapshot)
    if refused_only:
        return found
    text = named_in_text(snapshot)
    return [*found, *_numbers(snapshot, text), *_lists(snapshot, text), *_bare(snapshot)]


PROBLEMS = {"avoided word": Problem.AVOIDED_WORD, textrefs.BARE: Problem.NAMED_BARE, textrefs.DANGLING: Problem.DANGLING_ADDRESS}


def on_write(snapshot: Snapshot, texts: Mapping[str, str]) -> list[Finding]:
    """The gaps a write refuses, as findings compared before and after it (`ogy.writes.commit`): only a sentence the write
    changed holds a new one."""
    found = gaps(snapshot, textrefs.removed_ids(texts), refused_only=True)
    return [Finding(PROBLEMS[gap.rule], gap.text.path, gap.detail, gap.text.address) for gap in found if gap.rule in REFUSED]


def text_work(snapshot: Snapshot, gone: Collection[str]) -> list[tuple[str, str, str]]:
    """The gaps that stand, one piece of work per entry and rule (address, status, note: the details); a recorded answer is
    never work."""
    found: dict[tuple[str, str], list[str]] = {}
    for gap in gaps(snapshot, gone):
        if not gap.text.recorded:
            found.setdefault((str(gap.text.address), gap.rule), []).append(gap.detail)
    return [(address, rule, "; ".join(dict.fromkeys(notes))) for (address, rule), notes in sorted(found.items())]
