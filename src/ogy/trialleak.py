"""A trial answer that reached the knowledge base: `ogy check` reports an answer whose `said` is `trial`, or that is stamped
`where: ai:ogy/trial`, or dated the year 9999 (the stamp a trial gives its answer, `ogy.trial`). A trial runs on a scratch
copy (`ogy.scratch`) and keeps nothing, so such an answer is a leak, never the owner's word; it is an error until removed by
hand from the decision. No answered text is read beyond those three marks.

Bead ogy-z0i4 (no decision asks it yet; the report names this).
"""

from ogy.model import Finding, Problem
from ogy.settle import answers_key
lazy from ogy.snapshot import Snapshot
lazy from ogy.source import Source

SAID, WHERE, YEAR = "trial", "ai:ogy/trial", 9999


def check_trial_leaks(snapshot: Snapshot, _source: Source | None = None) -> list[Finding]:
    """Every answer on a decision that carries a mark of a trial."""
    kind = snapshot.ontology.settling_kind()
    if kind is None or kind.settling is None:
        return []
    names, key = kind.settling, answers_key(snapshot)
    found: list[Finding] = []
    for address, entry in sorted(snapshot.entries.items()):
        held = entry.fields.get(key) if key else None
        for answer in held if isinstance(held, list) else ():
            if not isinstance(answer, dict):
                continue
            at = str(answer.get(names.at) or "")
            marks = [
                mark
                for mark, hit in (
                    (f"said {SAID!r}", str(answer.get(names.said)).strip() == SAID),
                    (f"where {WHERE}", str(answer.get(names.where)) == WHERE),
                    (f"dated {at}", at.startswith(f"{YEAR}-")),
                )
                if hit
            ]
            if marks:
                detail = f"an answer of a trial ({', '.join(marks)}) is in the knowledge base: a trial keeps nothing; remove it"
                found.append(Finding(Problem.TRIAL_ANSWER, entry.path, detail, address))
    return found
