"""Prevention is built first: while a rule that an answered decision set to hold decisions or review rounds is unbuilt, a new
decision (one with no answer yet) is written but held out of every review round until that rule is built; a starter review
card (a decision in its layer's inbox area) is excepted.

A rule holds decisions or review rounds when it `constrains` the product's entity for either (`HOLDS`, the entities ogy's own
knowledge base names; a knowledge base with neither holds nothing). It is unbuilt while its built line does not match it now,
as `ogy work` says. A decision asked again is no new decision and is never held.

Built here: decision product/capture/decision/prevention-built-first.
"""

lazy from collections.abc import Mapping

from ogy import built
from ogy.settle import decisions
lazy from ogy.built import Line
lazy from ogy.model import Address
lazy from ogy.snapshot import Snapshot

HOLDS = frozenset({"product/review/entity/decision", "product/review/entity/review-round"})
RULE = "rule"


def _holds(snapshot: Snapshot, address: Address) -> bool:
    links = snapshot.entries[address].fields.get("constrains")
    return isinstance(links, list) and any(str(snapshot.resolve(str(link)) or link) in HOLDS for link in links)


def holding(snapshot: Snapshot, record: Mapping[str, Line]) -> list[Address]:
    """The unbuilt rules an answer in force set that hold decisions or review rounds, in address order."""
    found: set[Address] = set()
    for decision in decisions(snapshot):
        force = decision.in_force
        if force is None or not force.by_answer:
            continue
        for text in force.sets:
            address = snapshot.resolve(text)
            if address is None or address not in snapshot.entries or address.kind != RULE or not _holds(snapshot, address):
                continue
            if built.work_left(record, {str(address): snapshot.build_hash(address)}):
                found.add(address)
    return sorted(found, key=str)


def held(snapshot: Snapshot, record: Mapping[str, Line]) -> tuple[frozenset[Address], list[Address]]:
    """The decisions held out of review rounds, and the unbuilt rules that hold them (both empty when none is unbuilt)."""
    rules = holding(snapshot, record)
    if not rules:
        return frozenset(), []
    inbox = snapshot.ontology.declared.inbox
    return frozenset(item.address for item in decisions(snapshot) if not item.answers and item.address.area != inbox), rules


def line(decisions_held: int, rules: tuple[str, ...]) -> list[str]:
    """The line a review ends with while decisions are held; nothing when none is."""
    if not decisions_held:
        return []
    return [f"held out of review: {decisions_held} new decision(s) until built: {', '.join(rules)} (ogy work)"]
