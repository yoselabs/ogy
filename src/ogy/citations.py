"""What cites an answered decision, so that one whose answer sets no entry stops being work (decision
software/cli/decision/answered-uncited-is-work, answered computed; decision software/cli/decision/where-a-code-answer-lands,
answered code-cites). A decision is cited by a kind file or field (`because`), by an entry (`because`), or by code: the text
"decision <address>" in a file `ogy.yml` lists in `cites`, read as plain text (decision
software/cli/decision/citations-outside-python). Computed, never stored.

Built here: decision software/cli/decision/answered-uncited-is-work.
"""

import re
lazy from collections.abc import Collection, Mapping

from ogy.kindreasons import cited as kind_cited
from ogy.settle import decisions
lazy from ogy.model import Address
lazy from ogy.snapshot import Snapshot

__all__ = ["cited", "cited_in", "uncited"]

CITE = re.compile(r"\bdecision\s+([a-z0-9_-]+/[a-z0-9_-]+/decision/[a-z0-9_-]+)")


def cited_in(texts: Mapping[str, str]) -> set[str]:
    """Every decision address the files name as "decision <address>"."""
    return {found for text in texts.values() for found in CITE.findall(text)}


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
