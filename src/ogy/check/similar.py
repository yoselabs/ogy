"""Decisions that ask or set the same thing: pairs flagged by `ogy check` (C8b), candidates shown by `ogy put`."""

from __future__ import annotations

import re
from itertools import combinations
from typing import TYPE_CHECKING

from ogy.effective.links import Finding
from ogy.entries.fingerprints import fingerprint
from ogy.entries.records import thaw_value
from ogy.entries.rules import Rule

if TYPE_CHECKING:
    from ogy.entries.model import Record, Value
    from ogy.storage.snapshot import Snapshot

WORD = re.compile(r"[a-z][a-z-]{3,}")
STOP = frozenset(
    ["what", "which", "when", "where", "does", "should", "that", "this", "with", "from", "have", "into", "than", "then", "whether"]
)
OVERLAP = 0.5  # Jaccard share of the main words of two questions


def decisions(snapshot: Snapshot) -> dict[str, Record]:
    return {address: entry for address, entry in snapshot.entries.items() if entry.text("kind") == "decision"}


def option_sets(option: Record) -> dict[str, Value]:
    """The option's `sets` mapping; empty when it sets nothing or holds a fill-in marker instead of a mapping."""
    sets = thaw_value(option.sets()) if option.has("sets") else None
    return sets if isinstance(sets, dict) else {}


def set_keys(entry: Record) -> dict[str, str]:
    """Each option's whole `sets` mapping, as a fingerprint keyed to the option id; an option that sets nothing is left out."""
    return {option.text("id"): fingerprint(sets) for option in entry.options() if (sets := option_sets(option))}


def set_addresses(entry: Record) -> set[str]:
    return {address for option in entry.options() for address in option_sets(option)}


def main_words(entry: Record) -> set[str]:
    return set(WORD.findall(entry.text("says").lower())) - STOP


def same_sets_pairs(snapshot: Snapshot) -> list[tuple[str, str, str, str]]:
    """(first, second, option of first, option of second) once per pair of decisions with options that set equal mappings."""
    by_key: dict[str, list[tuple[str, str]]] = {}
    for address, entry in decisions(snapshot).items():
        for option, key in set_keys(entry).items():
            by_key.setdefault(key, []).append((address, option))
    pairs: dict[tuple[str, str], tuple[str, str]] = {}
    for holders in by_key.values():
        for (first, one), (second, other) in combinations(sorted(holders), 2):
            if first != second:
                pairs.setdefault((first, second), (one, other))
    return [(first, second, *options) for (first, second), options in sorted(pairs.items())]


def check_same_sets(snapshot: Snapshot) -> list[Finding]:
    return [
        Finding(
            Rule.SAME_SETS_PAIR,
            first,
            f"{second} option {other} sets the same values at the same addresses as option {one}; merge the two or tell them apart",
            field_path="options",
            occurrence=("same-sets", second),
            snapshot=snapshot.context,
        )
        for first, second, one, other in same_sets_pairs(snapshot)
    ]


def similar_decisions(snapshot: Snapshot, entry: Record, address: str) -> list[tuple[str, str]]:
    """Decisions of `snapshot` like `entry`: (other address, why): same area and a set address, or most of the question's words."""
    area, addresses, words = entry.text("area"), set_addresses(entry), main_words(entry)
    found = []
    for other, candidate in sorted(decisions(snapshot).items()):
        if other == address:
            continue
        shared = addresses & set_addresses(candidate)
        theirs = main_words(candidate)
        overlap = len(words & theirs) / len(words | theirs) if words | theirs else 0.0
        if shared and candidate.text("area") == area:
            found.append((other, f"area {area}, sets {', '.join(sorted(shared))}"))
        elif overlap >= OVERLAP:
            found.append((other, f"{round(overlap * 100)}% of the question's main words"))
    return found
