"""Every option checked as if chosen, at its put: each option of a decision the put writes, other than the one in force, is
applied to a trial copy of the worktree as if the owner chose it, and the whole knowledge base is checked; an option whose
choice would bring a new finding refuses the put, so the owner's answer is never the write that fails. The trial files are
put back; nothing of it is kept. The precedent is `settle._cites_its_setter`, which refuses one such case at once.

Built here: decision software/writes/decision/every-option-would-land.
"""

lazy from collections.abc import Iterable

from ogy.model import Address, Finding, parse_address
from ogy.settle import Decision, answers_key, decisions, settling_of
from ogy.target import worktree_findings
from ogy.writes import PENDING, files, restore
lazy from ogy.edit import Editor
lazy from ogy.target import Target

AT = "9999-12-31T23:59:59+00:00"  # newer than every answer: the trial answer is the one in force


def _touched(found: list[Decision], written: Iterable[Address]) -> list[Decision]:
    """The decisions the put wrote: the decision or one of its parts, whose options set something."""
    homes = {address for text in written for address in [text, *_parents(text)]}
    return [decision for decision in found if decision.address in homes and any(decision.options.values())]


def _parents(address: Address) -> Iterable[Address]:
    at = address.parent()
    while at is not None:
        yield at
        at = at.parent()


def _choose(editor: Editor, decision: Decision, option: str) -> None:
    """The option as the owner's answer would leave it: an answer in force, then its `sets` written and its `null`s removed."""
    snapshot = editor.snapshot()
    names, key = decision.names, answers_key(snapshot)
    held = snapshot.entries[decision.address].fields.get(key)
    answer = {names.chose: option, names.said: "trial", names.at: AT, names.where: "ai:ogy/trial"}
    editor.update(decision.address, {key: [*(held if isinstance(held, list) else []), answer]})
    for text, given in sorted(decision.options[option].items()):
        now = editor.snapshot()
        address = now.resolve(text) or parse_address(text, now.ontology)
        if address is None:
            continue
        if given is None and address in now.entries:
            editor.remove(address)
        elif isinstance(given, dict):
            editor.update(address, given) if address in now.entries else editor.put(address, given)


def _key(finding: Finding) -> tuple[str, str, str]:
    """A finding as `ogy.writes.commit` compares them: the same problem at the same entry (or file) with the same detail."""
    return str(finding.problem), str(finding.address) if finding.address else finding.path, finding.detail


def would_fail(target: Target, editor: Editor, written: Iterable[Address]) -> list[str]:
    """Why the put is refused: each option of a decision it wrote whose choice would bring a new finding anywhere."""
    snapshot = editor.snapshot()
    if settling_of(snapshot) is None:
        return []
    touched = _touched(decisions(snapshot), list(written))
    trials = [(d, option) for d in touched for option in sorted(d.options) if option != (d.in_force.option if d.in_force else None)]
    if not trials:
        return []
    before = files(target)
    known = {_key(item) for item in worktree_findings(target)}
    problems: list[str] = []
    for decision, option in trials:
        try:
            _choose(editor, decision, option)
            new = [item for item in worktree_findings(target) if _key(item) not in known and item.problem not in PENDING]
        finally:
            restore(target, before)
        problems += [f"{decision.address}/{decision.names.option}/{option}, if chosen: {item}" for item in new]
    return problems
