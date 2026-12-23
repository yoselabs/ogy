"""A live entry whose every reason is dropped, retired or withdrawn stands without one (C4d)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.effective.assignments import effective_answers
from ogy.effective.links import Finding
from ogy.entries.rules import Rule
from ogy.events.reservations import removed_identities

if TYPE_CHECKING:
    from ogy.storage.snapshot import Snapshot

DROPPED = frozenset({"drop", "dropped", "retire", "retired"})


def dropped_decisions(snapshot: Snapshot) -> set[str]:
    """Decisions whose answer in force is a drop or retire option."""
    return {answer.decision for answer in effective_answers(snapshot) if answer.option.text("id") in DROPPED}


def check_orphans(snapshot: Snapshot) -> list[Finding]:
    """Flag a live entry with reasons, none of which is a live entry that was not dropped; an entry dropped itself is settled."""
    dropped = dropped_decisions(snapshot)
    removed = removed_identities(snapshot.history, snapshot.entries)[0]
    findings = []
    for address, entry in snapshot.entries.items():
        reasons = entry.strings("because")
        if not reasons or address in dropped:
            continue
        gone = [
            reason for reason in reasons if reason in dropped or (reason not in snapshot.entries and reason.partition("/")[2] in removed)
        ]
        dead = {reason: "dropped" if reason in dropped else "withdrawn" for reason in gone}
        if len(dead) == len(set(reasons)):
            named = ", ".join(f"{reason} ({state})" for reason, state in sorted(dead.items()))
            findings.append(
                Finding(
                    Rule.ORPHANED_ENTRY,
                    address,
                    f"every reason is gone: {named}; withdraw it, or cite a live reason",
                    field_path="because",
                    snapshot=snapshot.context,
                )
            )
    return findings
