"""Activate reviewed choices through the existing lock, receipt and atomic writer."""

from __future__ import annotations

from typing import TYPE_CHECKING

from process_lock import LockHeldError

from ogy.v3.candidates import option_snapshot, reviewed_history
from ogy.v3.field_fills import bind_options
from ogy.v3.fingerprints import fingerprint
from ogy.v3.history_events import new_event, require
from ogy.v3.links import Finding
from ogy.v3.model import Record, Value, record_data
from ogy.v3.receipts import ReceiptError, locked_review
from ogy.v3.records import thaw_value
from ogy.v3.rules import Rule
from ogy.v3.snapshot import Snapshot, load_locked, working_copy_root
from ogy.v3.transactions import BatchPreview
from ogy.v3.writer import refused, save_locked

if TYPE_CHECKING:
    from pathlib import Path


def selections(value: Value, said: str) -> list[Record]:
    require(isinstance(value, list) and bool(value), "answer requires a nonempty ordered choice list")
    if not isinstance(value, list):
        return []
    choices = []
    for member in value:
        require(isinstance(member, dict), "ambiguous reply: name a decision and option for each card")
        if not isinstance(member, dict):
            continue
        require({"decision", "option"} <= member.keys() <= {"decision", "option", "fills", "said"}, "invalid answer choice members")
        choice = Record(member)
        require(bool(choice.text("decision")) and bool(choice.text("option")), "ambiguous reply: name a decision and option")
        require(isinstance(choice.data.get("fills", {}), dict), "choice fills must be a mapping")
        paraphrase = choice.data.get("said", said)
        require(isinstance(paraphrase, str) and bool(paraphrase.strip()), "answer requires a live paraphrase in said")
        choices.append(choice)
    require(len({choice.text("decision") for choice in choices}) == len(choices), "duplicate answer card")
    return choices


def answer_data(
    snapshot: Snapshot, choice: Record, receipt: dict[str, Value], *, said: str, where: str, by: str, delegated: str | None
) -> tuple[dict[str, Value], dict[str, Value]]:
    address = choice.text("decision")
    require(
        not any(answer.decision == address for answer in reviewed_history(snapshot)), f"already answered: {address}; switching is slice 25"
    )
    entry = snapshot.entries[address]
    options = bind_options(entry, record_data(choice.child("fills")))
    selected = [option for option in options if option.text("id") == choice.text("option")]
    require(len(selected) == 1, f"unknown option for {address}: {choice.text('option')}")
    option = selected[0]
    require(option.known(), "effective answer requires a fully resolved reviewed option")
    effects = thaw_value(option.sets())
    require(isinstance(effects, dict), "effective answer requires resolved target effects")
    projected = option_snapshot(snapshot, option)
    require(not projected.errors, "answer effects produce invalid entries")
    before: dict[str, Value] = {}
    after: dict[str, Value] = {}
    content: dict[str, Value] = {}
    for target in {address, *(effects if isinstance(effects, dict) else {})}:
        for source, refs in ((snapshot, before), (projected, after)):
            live = source.entries.get(target)
            refs[target] = fingerprint(record_data(live)) if live is not None else None
            if live is not None:
                content[fingerprint(record_data(live))] = record_data(live)
    data: dict[str, Value] = {
        "operation": "answer",
        "where": where,
        "by": by,
        "before": before,
        "after": after,
        "choice": {key: value for key, value in record_data(choice).items() if key != "said"},
        "said": choice.data.get("said", said),
        "receipt": receipt,
        "condition": "effective",
        "supersedes": [],
    }
    area_members = grant_members(snapshot, option)
    if area_members:
        data["area_members"] = area_members
    if delegated is not None:
        data["delegated"] = delegated
    return data, content


def grant_members(snapshot: Snapshot, option: Record) -> dict[str, Value]:
    """Capture the chosen grant's boundary once, from the lock-held reviewed entries."""
    members: dict[str, Value] = {}
    for target in option.child("delegates").strings("targets"):
        if target.startswith("area/"):
            decisions: list[Value] = [
                identity
                for identity, member in sorted(snapshot.entries.items())
                if member.text("kind") == "decision" and member.text("area") == target.removeprefix("area/")
            ]
            members[target] = decisions
    return members


def answer_batch(
    root: Path,
    choices: Value,
    meaning: str,
    *,
    said: str = "",
    where: str = "unknown",
    by: str = "agent",
    delegated: str | None = None,
    repository: Path | None = None,
) -> BatchPreview:
    """Reject any stale member before generating final events; publish all or none."""
    try:
        selected = selections(choices, said)
        addresses = [choice.text("decision") for choice in selected]
        fills = {choice.text("decision"): record_data(choice.child("fills")) for choice in selected}
        root = working_copy_root(root, repository)
        with locked_review(root, addresses, meaning, by=by, delegated=delegated, fills=fills, repository=repository) as receipt:
            current = load_locked(root, repository=repository)
            events: dict[str, Value] = {}
            content: dict[str, Value] = {}
            prepared = []
            for choice in selected:
                data, retained = answer_data(current, choice, receipt, said=said, where=where, by=by, delegated=delegated)
                prepared.append(data)
                content.update(retained)
            for data in prepared:
                identity, event = new_event(data)
                events[identity] = record_data(event)
            return save_locked(root, current, {"members": [], "inspection": {}}, events, content)
    except ReceiptError as error:
        rule = {"R2": Rule.INSPECTED_TARGET, "R3": Rule.ASSENT}[error.code]
        return BatchPreview(None, (Finding(rule, "answer", str(error), occurrence=("answer", "receipt"), snapshot=Snapshot().context),))
    except (ValueError, LockHeldError) as error:
        return refused(Snapshot(), str(error))
