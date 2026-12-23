"""Refusals at `put` that stop a known class of slip at the write: a stale pick, an unnamed removal, a reasonless creation."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import TYPE_CHECKING

from ogy.check.lean_language import refuse_lean_language
from ogy.check.proposed_words import refuse_proposed_words
from ogy.check.reasons import foundational, grounded
from ogy.effective.assignments import effective_answers
from ogy.effective.links import Finding
from ogy.entries.rules import Rule

if TYPE_CHECKING:
    from ogy.entries.batch import BatchMember
    from ogy.entries.model import Record
    from ogy.storage.snapshot import Snapshot


def refuse_slips(source: Snapshot, candidate: Snapshot, members: tuple[BatchMember, ...]) -> list[Finding]:
    """Findings (all R1) for the batch's own writes only; entries the batch does not touch are never examined."""
    touched = [member for member in members if member.operation in {"create", "patch"} and member.address in candidate.entries]
    decisions = [member for member in touched if member.address.startswith("decision/")]
    findings = unnamed_removals(source, candidate, decisions)
    if any(member.operation == "create" for member in decisions):
        findings += reasonless_creations(candidate, [member for member in decisions if member.operation == "create"])
    if decisions:
        findings += stale_picks(source, candidate, decisions)
    return [*findings, *refuse_proposed_words(source, candidate, tuple(touched)), *refuse_lean_language(source, candidate, tuple(touched))]


def names(address: str, text: str) -> bool:
    """`text` names an address when it contains the whole address, its id (the part after the kind) or its last segment."""
    last = re.split(r"[/#]", address)[-1]
    wanted = {address, address.partition("/")[2], last} - {""}
    lowered = text.lower()
    return any(item.lower() in lowered for item in wanted)


def nulled(entry: Record | None) -> dict[tuple[str, str], str]:
    """(option id, address) -> the text an author gave the option, for every address its `sets` null."""
    result: dict[tuple[str, str], str] = {}
    for option in entry.options() if entry else ():
        sets = option.sets()
        if isinstance(sets, Mapping):
            for address, value in sets.items():
                if value is None:
                    result[(option.text("id"), address)] = f"{option.text('label')} {option.text('says')}"
    return result


def unnamed_removals(source: Snapshot, candidate: Snapshot, decisions: list[BatchMember]) -> list[Finding]:
    findings = []
    for member in decisions:
        before = nulled(source.entries.get(member.address))
        for (option, address), text in nulled(candidate.entries[member.address]).items():
            if before.get((option, address)) == text or names(address, text):
                continue
            message = f"option {option} nulls {address} but its label or says does not name it; say what it removes"
            findings.append(
                Finding(Rule.UNNAMED_REMOVAL, member.address, message, field_path=f"options.{option}.label", snapshot=candidate.context)
            )
    return findings


def reasonless_creations(candidate: Snapshot, creations: list[BatchMember]) -> list[Finding]:
    rooted = grounded(candidate)
    return [
        Finding(
            Rule.CREATE_NEEDS_REASON,
            member.address,
            "a new decision needs a `because` that chains to a pain or a settled principle",
            field_path="because",
            snapshot=candidate.context,
        )
        for member in creations
        if member.address not in rooted and not foundational(candidate, candidate.entries[member.address])
    ]


def stale_picks(source: Snapshot, candidate: Snapshot, decisions: list[BatchMember]) -> list[Finding]:
    """A touched decision whose `proposal.chose` names an option other than an answer in force; options unchanged."""
    answered: dict[str, set[str]] = {}
    for answer in effective_answers(candidate):
        answered.setdefault(answer.decision, set()).add(answer.option.text("id"))
    findings = []
    for member in decisions:
        entry, before = candidate.entries[member.address], source.entries.get(member.address)
        chose = entry.child("proposal").text("chose")
        if not chose or not answered.get(member.address) or chose in answered[member.address]:
            continue
        if before and before.child("proposal").text("chose") == chose and answered_before(source, member.address, chose):
            continue  # already stale before this batch and left as it was: not a new write
        if before and before.options() != entry.options():
            continue  # the batch changes the options: it asks again
        message = f"proposal.chose is {chose} but the answer in force is {', '.join(sorted(answered[member.address]))}; set chose to it"
        findings.append(Finding(Rule.STALE_PICK, member.address, message, field_path="proposal.chose", snapshot=candidate.context))
    return findings


def answered_before(source: Snapshot, address: str, chose: str) -> bool:
    """True when an answer already in force on `address` differed from `chose` (so the staleness is not from this batch)."""
    options = {answer.option.text("id") for answer in effective_answers(source) if answer.decision == address}
    return bool(options) and chose not in options
