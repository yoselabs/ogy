"""Activate reviewed choices through the existing lock, receipt and atomic writer."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from ogy.effective.assignments import effective_answers
from ogy.effective.links import Finding
from ogy.effective.postponement import NAME_A_DATE, until_instant
from ogy.entries.field_fills import bind_options
from ogy.entries.fingerprints import entry_image
from ogy.entries.model import Record, Value, record_data
from ogy.entries.records import thaw_value
from ogy.entries.rules import Rule
from ogy.entries.values import binding_marker
from ogy.events.bases import event_bases
from ogy.events.history import extend_history
from ogy.events.history_events import new_event, require
from ogy.events.receipt_records import reviewed_area_members
from ogy.events.speaker import person_name
from ogy.review.receipts import ReceiptError, reviewed_under_lock
from ogy.review.transitions import answer_transition
from ogy.storage.git_reader import configured_user_name
from ogy.storage.snapshot import Snapshot, working_copy_root
from ogy.storage.storage_lock import BusyError
from ogy.write.transactions import BatchPreview
from ogy.write.writer import refused, save_locked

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
        require("condition" not in member, f"`condition` is gone: to postpone, give `until` and {NAME_A_DATE}")
        require(
            {"decision"} <= member.keys() <= {"decision", "option", "fills", "said", "until", "note"},
            "invalid answer choice members",
        )
        choice = Record(member)
        named = bool(choice.text("option")) if "option" in member else "until" in member
        require(bool(choice.text("decision")) and named, "ambiguous reply: name a decision and option; only `until` may omit the option")
        require("option" in member or not member.get("fills"), "fills belong to an option: name the option they fill")
        require(isinstance(choice.data.get("fills", {}), dict), "choice fills must be a mapping")
        if "note" in choice.data:
            require(isinstance(choice.value("note"), str) and bool(choice.text("note").strip()), "note must be nonempty text")
        paraphrase = choice.data.get("said", said)
        require(isinstance(paraphrase, str) and bool(paraphrase.strip()), "answer requires a live paraphrase in said")
        choices.append(choice)
    require(len({choice.text("decision") for choice in choices}) == len(choices), "duplicate answer card")
    return choices


def reviewed_choice(snapshot: Snapshot, choice: Record) -> Record:
    """The option the choice names, its fills bound; empty for a postponement that names none."""
    if not choice.has("option"):
        return Record({})
    address = choice.text("decision")
    options = bind_options(snapshot.entries[address], record_data(choice.child("fills")))
    selected = [option for option in options if option.text("id") == choice.text("option")]
    require(len(selected) == 1, f"unknown option for {address}: {choice.text('option')}")
    return selected[0]


def answer_data(
    snapshot: Snapshot, choice: Record, receipt: dict[str, Value], *, said: str, where: str, by: str, delegated: str | None
) -> tuple[dict[str, Value], dict[str, Value]]:
    address = choice.text("decision")
    option = reviewed_choice(snapshot, choice)
    pending = "until" in choice.data
    until = until_instant(choice.value("until")) if pending else ""
    require(pending or option.known(), "effective answer requires a fully resolved reviewed option")
    effects = thaw_value(option.sets())
    require(isinstance(effects, dict) and not binding_marker(effects), "answer requires resolved target effects")
    transition = answer_transition(snapshot, address, option, pending=pending)
    held = next((answer for answer in effective_answers(snapshot) if answer.decision == address), None)
    require(
        held is None or delegated is None or held.option.text("id") != option.text("id"),
        f"same option: {address}#{option.text('id')}; only a person's answer confirms one",
    )
    projected = transition.snapshot
    require(not projected.errors, "answer effects produce invalid entries")
    before: dict[str, Value] = {}
    after: dict[str, Value] = {}
    content: dict[str, Value] = {}
    for target in transition.targets:
        for source, refs in ((snapshot, before), (projected, after)):
            refs[target] = reference = entry_image(source.entries, target)
            if reference is not None:
                content[reference] = record_data(source.entries[target])
    members = {"decision", "option", "fills"} if choice.has("option") else {"decision"}
    data: dict[str, Value] = {
        "operation": "answer",
        "where": where,
        "by": by,
        "before": before,
        "after": after,
        "choice": {key: value for key, value in record_data(choice).items() if key in members},
        "said": choice.data.get("said", said),
        "receipt": receipt,
        "condition": "pending" if pending else "effective",
        "supersedes": list(transition.supersedes),
    }
    if pending:
        data["until"] = until
    if "note" in choice.data:
        data["note"] = choice.value("note")
    area_members = reviewed_area_members(Record(receipt), address, option.text("id"))
    if area_members:
        data["area_members"] = area_members
    if delegated is not None:
        data["delegated"] = delegated
    initializes = frozenset(effects) if not pending and isinstance(effects, dict) else frozenset()
    return event_bases(snapshot, data, initializes=initializes), content


def refuse_shared_targets(prepared: list[tuple[str, dict[str, Value]]]) -> None:
    """Every choice is prepared against the same reviewed state: a switch cannot share a target with another effective answer."""
    effective = [(decision, data) for decision, data in prepared if data["condition"] == "effective"]
    for index, (decision, data) in enumerate(effective):
        for other, rival in effective[index + 1 :]:
            shared = sorted(targets(data) & targets(rival))
            if shared and (data["supersedes"] or rival["supersedes"]):
                message = f"answers in one batch share {shared[0]} with a switch: {decision}, {other}; answer them one at a time"
                raise ValueError(message)


def targets(data: dict[str, Value]) -> set[str]:
    before = data["before"]
    return set(before) if isinstance(before, dict) else set()


def answer_batch(
    root: Path,
    choices: Value,
    meaning: str,
    *,
    said: str = "",
    where: str = "unknown",
    by: str = "agent",
    delegated: str | None = None,
    name: str | None = None,
    repository: Path | None = None,
    known: Snapshot | None = None,
) -> BatchPreview:
    """Reject any stale member before generating final events; publish all or none."""
    try:
        selected = selections(choices, said)
        addresses = [choice.text("decision") for choice in selected]
        fills = {choice.text("decision"): record_data(choice.child("fills")) for choice in selected}
        root = working_copy_root(root, repository)
        name = person_name(by, name, lambda: configured_user_name(root))
        review = reviewed_under_lock(root, addresses, meaning, by=by, delegated=delegated, fills=fills, repository=repository, known=known)
        with review as (current, receipt):
            events: dict[str, Value] = {}
            content: dict[str, Value] = {}
            prepared = []
            for choice in selected:
                data, retained = answer_data(current, choice, receipt, said=said, where=where, by=by, delegated=delegated)
                prepared.append((choice.text("decision"), data))
                content.update(retained)
            refuse_shared_targets(prepared)
            for _, data in prepared:
                if name is not None:
                    data["name"] = name  # before new_event, so the seal covers it
                chained = replace(current, history=extend_history(current.history, events, {}))
                bases = data.get("base", {})
                completed = event_bases(chained, data, initializes=frozenset(bases) if isinstance(bases, dict) else frozenset())
                identity, event = new_event(completed)
                events[identity] = record_data(event)
            return save_locked(root, current, {"members": [], "inspection": {}}, events, content)
    except ReceiptError as error:
        rule = {"R1": Rule.HISTORY_FORK, "R2": Rule.INSPECTED_TARGET, "R3": Rule.ASSENT}[error.code]
        return BatchPreview(None, (Finding(rule, "answer", str(error), occurrence=("answer", "receipt"), snapshot=Snapshot().context),))
    except (ValueError, BusyError) as error:
        return refused(Snapshot(), str(error))
