"""One owner-grant rule for displayed eligibility and answer activation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.fingerprints import fingerprint
from ogy.v3.history_keys import require
from ogy.v3.model import EffectiveAnswer, Record, Value, record_data
from ogy.v3.speaker import validate_owner_delegation

if TYPE_CHECKING:
    from collections.abc import Mapping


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
) -> Record:
    """Compute live owner grants; validate answers against live and retained eligibility.

    Historical receipt decoding supplies only retained eligibility and event references:
    later revocation must not retroactively invalidate an earlier authorized answer.
    Activation supplies the current effective projection while holding the writer lock.
    """
    grants: dict[str, Value] = {}
    accounts = events or {}
    owners = {answer.id for answer in answers if answer.decision == decision and accounts.get(answer.id, Record({})).text("by") == "owner"}
    if live:
        for answer in sorted(answers, key=lambda item: item.id):
            source = accounts.get(answer.id, Record({}))
            entry = (entries or {}).get(answer.decision)
            grant = answer.option.child("delegates")
            if (
                not owners
                and entry is not None
                and any(candidate == answer.option for candidate in entry.options())
                and source.text("by") == "owner"
                and not source.has("delegated")
                and answer.decision != decision
                and {decision, f"area/{area}"} & set(grant.strings("targets"))
            ):
                grants[answer.id] = {"fingerprint": fingerprint(grant.data), **grant.data}
    block = Record({"owner": "owner", "grants": grants}, readonly=True) if live else displayed or Record({})
    if event is None:
        return block
    by = event.text("by")
    delegated = event.text("delegated") if event.has("delegated") else None
    require(by in {"owner", "agent"}, "unknown answer identity")
    validate_owner_delegation(by, delegated)
    if by == "agent":
        require(option is None or not option.has("delegates"), f"agent answers cannot grant authority: {decision}")
        owners.update(
            item.text("event")
            for item in event.records("supersedes")
            if accounts.get(item.text("event"), Record({})).text("by") == "owner"
            and accounts[item.text("event")].text("operation") == "answer"
        )
        require(not owners, f"agent answers cannot replace owner answer: {', '.join(sorted(owners))}")
        if displayed is not None:
            require(
                delegated is not None and delegated in record_data(displayed.child("grants")),
                f"missing displayed authority basis for {decision}",
            )
        if live:
            require(
                delegated is not None and delegated in record_data(block.child("grants")),
                f"missing effective owner grant for {decision}: {delegated}",
            )
    return block
