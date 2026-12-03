"""What cites an answered decision, so that one whose answer sets no entry stops being work (decision
software/cli/decision/answered-uncited-is-work, answered computed; decision software/cli/decision/where-a-code-answer-lands,
answered code-cites). A decision is cited by a kind file or field (`because`), by an entry (`because`), or by code: the text
"decision <address>" in a file `ogy.yml` lists in `cites`, read as plain text (decision
software/cli/decision/citations-outside-python). Computed, never stored.

A citation may name the option it built: "decision <address>, answered <option>" (or "(answered <option>)"). A decision cited
in code whose answer in force chose an option no citation names is work while a citation names another option, or while its
answers chose more than one option: the newer answer is not built yet (`rebuilt`).

Built here: decision software/cli/decision/answered-uncited-is-work.
"""

import re
lazy from collections.abc import Collection, Mapping

from ogy.kindreasons import cited as kind_cited
from ogy.settle import decisions
lazy from ogy.model import Address
lazy from ogy.snapshot import Snapshot

__all__ = ["built_as", "cited", "cited_in", "rebuilt", "uncited"]

CITE = re.compile(r"\bdecision\s+([a-z0-9_-]+/[a-z0-9_-]+/decision/[a-z0-9_-]+)")
_BUILT_AS = re.compile(CITE.pattern + r"(?:,\s*|\s*\(|\s+)answered\s+([a-z0-9_-]+)")


def cited_in(texts: Mapping[str, str]) -> set[str]:
    """Every decision address the files name as "decision <address>"."""
    return {found for text in texts.values() for found in CITE.findall(text)}


def built_as(texts: Mapping[str, str]) -> dict[str, frozenset[str]]:
    """Every decision the files cite, with the options its citations name as built (none: no citation names one)."""
    found: dict[str, set[str]] = {address: set() for address in cited_in(texts)}
    for text in texts.values():
        for address, option in _BUILT_AS.findall(text):
            found[address].add(option)
    return {address: frozenset(options) for address, options in found.items()}


def rebuilt(snapshot: Snapshot, code: Mapping[str, Collection[str]]) -> list[tuple[Address, str, list[str]]]:
    """The decisions cited in code whose answer in force chose an option no citation names, while a citation names another or
    its answers chose more than one: each with that option and the options the citations name."""
    found = []
    for decision in decisions(snapshot):
        force, named = decision.in_force, code.get(str(decision.address))
        if force is None or not force.by_answer or named is None or force.option in named:
            continue
        if named or len({answer.chose for answer in decision.answers}) > 1:
            found.append((decision.address, force.option, sorted(named)))
    return found


def cited(snapshot: Snapshot, code: Collection[str]) -> set[str]:
    """Every decision a kind file or field, an entry (`because`) or code (`code`: the decisions the source files cite) names."""
    because = snapshot.ontology.roles.because
    found = kind_cited(snapshot.ontology) | set(code)
    return found | {str(target) for address in snapshot.entries for target in snapshot.links.forward(address, because)}


def uncited(snapshot: Snapshot, code: Collection[str]) -> list[Address]:
    """The answered decisions whose answer in force sets no entry and that nothing cites: work left."""
    named = cited(snapshot, code)
    found = []
    for decision in decisions(snapshot):
        force = decision.in_force
        if force is not None and force.by_answer and not force.sets and str(decision.address) not in named:
            found.append(decision.address)
    return sorted(found)
