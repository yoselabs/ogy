"""A text field that declares `words: N` holds one line of fewer than N words (an option's `decided`).

Built here: decision product/inspection/decision/decision-statement.
"""

from ogy.model import Finding, Problem
lazy from ogy.snapshot import Snapshot
lazy from ogy.source import Source


def check_words(snapshot: Snapshot, _source: Source | None = None) -> list[Finding]:
    found: list[Finding] = []
    for address, entry in sorted(snapshot.entries.items()):
        for field, spec in snapshot.ontology.specs(snapshot.kind_of(address)).items():
            if spec.words is None or (text := entry.text(field)) is None:
                continue
            if "\n" in text.strip() or len(text.split()) >= spec.words:
                detail = f"{field} is one line of under {spec.words} words, not {len(text.split())}"
                found.append(Finding(Problem.TOO_LONG, entry.path, detail, address))
    return found
