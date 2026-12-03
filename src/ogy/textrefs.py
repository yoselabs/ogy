"""Entries named in text. A hyphenated id of a live entry named bare is a gap: it is written as its backticked full address,
which ogy resolves and lists as a link (`ogy.prose.mentions`). An address in text resolves to a live or a removed entry, or
to one an option would add; a "decision <address>" in a file `ogy.yml` lists in `cites` resolves too (`ogy check`). A
backticked `ogy <command>` names a command ogy has (a placeholder such as `ogy <command>` names none).

What is read as a name: the id of a top-level entry, with a hyphen and at least `LEAST` characters, that is no glossary word
and no area (one-word and short ids are everyday words). The entry's own id is not read in its own text.

Built here: decision software/writes/decision/named-entries-are-links.
Built here: decision software/writes/decision/addresses-in-text-resolve, answered commands-too.
"""

import re
lazy from collections.abc import Collection, Iterator, Mapping

from ogy import config, removed
from ogy.base import read_ledgers
from ogy.citations import CITE
from ogy.commandnames import COMMANDS
from ogy.layout import REMOVED_FILE
from ogy.model import Address, Finding, Problem, parse_address
from ogy.prose import TICKS, Text, addresses, heads, sentences
from ogy.settle import decisions
lazy from ogy.snapshot import Snapshot
lazy from ogy.source import Source

LEAST = 8  # shorter hyphenated ids (do-now) are compounds a sentence uses as words
BARE = "named bare"
DANGLING = "dangling address"
COMMAND = "unknown command"


def named(snapshot: Snapshot) -> dict[str, list[Address]]:
    """The ids read as names: each with the entries that hold it."""
    ontology = snapshot.ontology
    skip = {kind.kind for kind in (ontology.glossary_kind(), ontology.area_kind()) if kind}
    found: dict[str, list[Address]] = {}
    for address in sorted(snapshot.entries):
        if len(address.path) == 1 and "-" in address.key and len(address.key) >= LEAST and address.kind not in skip:
            found.setdefault(address.key, []).append(address)
    return found


def _pattern(ids: Collection[str]) -> re.Pattern[str] | None:
    if not ids:
        return None
    return re.compile(r"(?<![\w/.<-])(" + "|".join(sorted(map(re.escape, ids), key=len, reverse=True)) + r")(?![\w/-])")


def _top(address: Address) -> Address:
    return Address(address.layer, address.area, address.path[:1])


def bare(snapshot: Snapshot) -> Iterator[tuple[Text, str, str]]:
    """Each sentence naming an id bare, with the id and the addresses to write instead (`a | b` when two areas hold it)."""
    ids = named(snapshot)
    pattern = _pattern(ids)
    if pattern is None:
        return
    starts, ontology = heads(snapshot), snapshot.ontology
    for item in sentences(snapshot):
        own = _top(item.address).key
        text = TICKS.sub(lambda m: " " if addresses(m.group(0), starts, ontology) else m.group(0), item.text)
        seen = {m.group(1) for m in pattern.finditer(text)} - {own}
        for key in sorted(seen):
            yield item, key, " | ".join(f"`{a}`" for a in ids[key])


def removed_ids(texts: Mapping[str, str]) -> frozenset[str]:
    """The addresses the `removed.yml` files of `{path: text}` record (each item's id is its full address)."""
    ledgers, _ = removed.parse({rel: text for rel, text in texts.items() if rel.rsplit("/", 1)[-1] == REMOVED_FILE})
    return frozenset(item.id for ledger in ledgers.values() for item in ledger.items)


def _known(snapshot: Snapshot, gone: Collection[str]) -> set[str]:
    """Every address text may name: live, removed (or a part of a removed entry), or one an option or a proposal sets."""
    found = {str(address) for address in snapshot.entries} | set(gone)
    for decision in decisions(snapshot):
        found |= {text for sets in decision.options.values() for text in sets}
    return found


def dangling(snapshot: Snapshot, gone: Collection[str]) -> Iterator[tuple[Text, str]]:
    """Each sentence naming an address that resolves to nothing live, removed or set by an option."""
    known, starts, ontology = _known(snapshot, gone), heads(snapshot), snapshot.ontology
    for item in sentences(snapshot):
        for token in dict.fromkeys(addresses(item.text, starts, ontology)):
            if token not in known and not any(token.startswith(f"{old}/") for old in gone):
                yield item, token


def commands(snapshot: Snapshot) -> Iterator[tuple[Text, str]]:
    """Each sentence naming, backticked, an `ogy` command ogy does not have (one it never had, or one it removed)."""
    for item in sentences(snapshot):
        for span in dict.fromkeys(TICKS.findall(item.text)):
            words = span.split()
            if len(words) > 1 and words[0] == "ogy" and words[1][0] not in "-<" and words[1] not in COMMANDS:
                yield item, words[1]


def check_citations(snapshot: Snapshot, source: Source) -> list[Finding]:
    """A "decision <address>" in a file `ogy.yml` lists in `cites` that is no decision, live or removed."""
    text = source.repo_file(config.CONFIG_FILE)
    if not text:
        return []
    cited = source.cited_texts(config.parse(text).cites)
    gone = {item.id for ledger in read_ledgers(source)[0].values() for item in ledger.items}
    return [
        Finding(Problem.DANGLING_ADDRESS, path, f"cites decision {found}, which is no decision, live or removed")
        for path, body in sorted(cited.items())
        for found in sorted(set(CITE.findall(body)))
        if found not in gone and (parse_address(found, snapshot.ontology) not in snapshot.entries)
    ]
