"""Every option checked as if chosen, at its put: each option of a decision the put writes, other than the one in force, is
applied to a scratch copy of the repository (`ogy.scratch`, never the worktree, so a killed trial leaves nothing there) as if
the owner chose it, and the whole knowledge base is checked; an option whose choice would bring a new finding refuses the put,
so the owner's answer is never the write that fails. Nothing of the trial is kept.
The precedent is `settle._cites_its_setter`, which refuses one such case at once.

An option is tried when it has an effect: any field the option kind declares as carrying meaning beside its label
(`ogy.meaning`), `sets` or `delegates`.

Built here: decision software/writes/decision/every-option-would-land.
Bead ogy-z0i4 (no decision asks it yet; the report names this).
Built here: decision software/writes/decision/option-effects-declared.
"""

lazy from collections.abc import Iterable

from ogy.edit import Editor
from ogy.meaning import effect
from ogy.model import Problem
from ogy.scratch import scratch
from ogy.settle import Decision, answers_key, decisions, settling_of
from ogy.target import worktree_findings
from ogy.writes import PENDING, WriteRefusedError, _apply, files, restore, utc_now
lazy from ogy.model import Address, Finding
lazy from ogy.snapshot import Snapshot
lazy from ogy.target import Target

OWN = PENDING | {Problem.TRIAL_ANSWER}  # the trial's own answer is no finding of the option
AT = "9999-12-31T23:59:59+00:00"  # newer than every answer: the trial answer is the one in force


def _touched(snapshot: Snapshot, found: list[Decision], written: Iterable[Address]) -> list[Decision]:
    """The decisions the put wrote: the decision or one of its parts, with an option that has an effect."""
    homes = {address for text in written for address in [text, *_parents(text)]}
    return [d for d in found if d.address in homes and any(_acts(snapshot, d, key) for key in d.options)]


def _acts(snapshot: Snapshot, decision: Decision, key: str) -> bool:
    """The option gives a field with an effect."""
    kind, entry = snapshot.ontology.get(decision.names.option), snapshot.entries.get(decision.address.part(decision.names.option, key))
    return bool(kind and entry and effect(kind, entry.fields))


def _parents(address: Address) -> Iterable[Address]:
    at = address.parent()
    while at is not None:
        yield at
        at = at.parent()


def _choose(target: Target, editor: Editor, decision: Decision, option: str) -> None:
    """The option as the owner's answer would leave it: an answer in force, then its `sets` applied by the answer's own path,
    so a `null` on an existing entry is a removal recorded with the decision as its why (`writes._apply`)."""
    snapshot = editor.snapshot()
    names, key = decision.names, answers_key(snapshot)
    held = snapshot.entries[decision.address].fields.get(key)
    answer = {names.chose: option, names.said: "trial", names.at: AT, names.where: "ai:ogy/trial"}
    editor.update(decision.address, {key: [*(held if isinstance(held, list) else []), answer]})
    _apply(target, editor, decision, option, utc_now)


def _key(finding: Finding) -> tuple[str, str, str]:
    """A finding as `ogy.writes.commit` compares them: the same problem at the same entry (or file) with the same detail."""
    return str(finding.problem), str(finding.address) if finding.address else finding.path, finding.detail


def would_fail(target: Target, editor: Editor, written: Iterable[Address]) -> list[str]:
    """Why the put is refused: each option of a decision it wrote whose choice would bring a new finding anywhere."""
    snapshot = editor.snapshot()
    if settling_of(snapshot) is None:
        return []
    touched = _touched(snapshot, decisions(snapshot), list(written))
    trials = [(d, option) for d in touched for option in sorted(d.options) if option != (d.in_force.option if d.in_force else None)]
    if not trials:
        return []
    problems: list[str] = []
    with scratch(target) as copy:
        before, known = files(copy), {_key(item) for item in worktree_findings(copy)}
        trial = Editor(copy.repo, copy.kb, copy.kinds())
        for decision, option in trials:
            try:
                _choose(copy, trial, decision, option)
                new = [item for item in worktree_findings(copy) if _key(item) not in known and item.problem not in OWN]
            except WriteRefusedError as error:
                new = list(error.reasons)
            finally:
                restore(copy, before)  # the copy only: the next option starts from the put as written
            problems += [f"{decision.address}/{decision.names.option}/{option}, if chosen: {item}" for item in new]
    return problems
