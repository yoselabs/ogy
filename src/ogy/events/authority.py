"""One owner-grant rule for displayed eligibility and answer activation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.entries.field_fills import bind_retained_option
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import EffectiveAnswer, Record, Value, record_data
from ogy.events.history_keys import require
from ogy.events.speaker import validate_owner_delegation

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping


def live_target(target: str, entries: Mapping[str, Record], retired: set[str]) -> bool:
    """A covering address must resolve to its current entry, with the named kind."""
    entry = entries.get(target)
    kind, _, identity = target.partition("/")
    return target not in retired and entry is not None and entry.text("kind") == kind and entry.text("id") == identity


def retired_entries(accounts: Mapping[str, Record]) -> set[str]:
    """Effective whole-entry loss is permanent even if an interrupted write left a file."""
    return {
        target
        for event in accounts.values()
        if event.text("condition") != "pending"
        for target, value in event.child("after").data.items()
        if value is None and event.child("before").value(target) is not None
    }


def unchanged_option(answer: EffectiveAnswer, source: Record, entries: Mapping[str, Record]) -> bool:
    """Compare current meaning using the owner's retained fill binding."""
    entry = entries.get(answer.decision)
    if entry is None or entry.text("kind") != "decision":
        return False
    fills = source.child("choice").value("fills")
    option = next((candidate for candidate in entry.options() if candidate.text("id") == answer.option.text("id")), None)
    if option is None:
        return False
    try:
        current = bind_retained_option(option, fills if isinstance(fills, dict) else {})
    except ValueError:
        # A removed or renamed marker can make the retained fill binding inapplicable.
        return False
    return current == answer.option


def live_grants(
    decision: str,
    area: str,
    answers: tuple[EffectiveAnswer, ...],
    accounts: Mapping[str, Record],
    entries: Mapping[str, Record],
    *,
    unchanged_inputs: Callable[[EffectiveAnswer], bool],
) -> dict[str, Value]:
    grants: dict[str, Value] = {}
    retired = retired_entries(accounts)
    for answer in sorted(answers, key=lambda item: item.id):
        source = accounts.get(answer.id, Record({}))
        grant = answer.option.child("delegates")
        covering = {decision} & set(grant.strings("targets"))
        target = f"area/{area}"
        if target in grant.strings("targets") and decision in source.child("area_members").strings(target):
            covering.add(target)
        if (
            source.text("by") == "owner"
            and not source.has("delegated")
            and answer.decision != decision
            and live_target(decision, entries, retired)
            and any(live_target(target, entries, retired) for target in covering)
            and live_target(answer.decision, entries, retired)
            and unchanged_option(answer, source, entries)
            and unchanged_inputs(answer)
        ):
            grants[answer.id] = {"fingerprint": fingerprint(grant.data), **grant.data}
    return grants


def membership_diagnostic(
    decision: str, area: str, delegated: str | None, accounts: Mapping[str, Record], answers: tuple[EffectiveAnswer, ...]
) -> str:
    source = accounts.get(delegated or "", Record({}))
    # Diagnose only the missing retained boundary; other revocation messages stay precise.
    if decision not in source.child("area_members").strings(f"area/{area}") and any(
        answer.id == delegated and f"area/{area}" in answer.option.child("delegates").strings("targets") for answer in answers
    ):
        return "; area membership not retained at grant time"
    return ""


def authority(
    decision: str,
    *,
    area: str = "",
    live: bool = False,
    answers: tuple[EffectiveAnswer, ...] = (),
    event: Record | None = None,
    option: Record | None = None,
    displayed: Record | None = None,
    events: Mapping[str, Record] | None = None,
    entries: Mapping[str, Record] | None = None,
    unchanged_inputs: Callable[[EffectiveAnswer], bool] | None = None,
) -> Record:
    """Compute live owner grants; validate answers against live and retained eligibility.

    Historical receipt decoding supplies only retained eligibility and event references:
    later revocation must not retroactively invalidate an earlier authorized answer.
    Activation supplies the current effective projection while holding the writer lock.
    """
    accounts = events or {}
    owners = {answer.id for answer in answers if answer.decision == decision and accounts.get(answer.id, Record({})).text("by") == "owner"}
    if live and not owners:
        require(unchanged_inputs is not None, "live authority requires reviewed input comparison")
    grants = (
        live_grants(decision, area, answers, accounts, entries or {}, unchanged_inputs=unchanged_inputs)
        if live and not owners and unchanged_inputs is not None
        else {}
    )
    block = Record({"owner": "owner", "grants": grants}, readonly=True) if live else displayed or Record({})
    if event is None:
        return block
    by = event.text("by")
    delegated = event.text("delegated") if event.has("delegated") else None
    require(by in {"owner", "agent"}, "unknown answer identity")
    validate_owner_delegation(by, delegated)
    if by == "agent":
        diagnostic = membership_diagnostic(decision, area, delegated, accounts, answers) if live else ""
        require(option is None or not option.has("delegates"), f"agent answers cannot grant authority: {decision}")
        owners.update(
            item.text("event")
            for item in event.records("supersedes")
            if accounts.get(item.text("event"), Record({})).text("by") == "owner"
            and accounts[item.text("event")].text("operation") == "answer"
        )
        require(not owners, f"agent answers cannot replace a person's answer: {', '.join(sorted(owners))}")
        if displayed is not None:
            require(
                delegated is not None and delegated in record_data(displayed.child("grants")),
                f"missing displayed authority basis for {decision}{diagnostic}",
            )
        if live:
            require(
                delegated is not None and delegated in record_data(block.child("grants")),
                f"missing effective owner grant for {decision}: {delegated}{diagnostic}",
            )
    return block
