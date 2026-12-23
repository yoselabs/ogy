"""A pain owes a guard: a citing decision names a refusal, check or test, or says why none can exist."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from ogy.effective.assignments import effective_content
from ogy.effective.links import Finding
from ogy.entries.model import Record, parse_fields
from ogy.entries.rules import Rule

if TYPE_CHECKING:
    from ogy.storage.snapshot import Snapshot

GUARD_WORDS = re.compile(r"\b(refus\w*|check\w*|test\w*|guard\w*)\b", re.IGNORECASE)
UNGUARDABLE = "unguardable"
EXCLUDED = {UNGUARDABLE, "not-now"}
MIN_REASON_WORDS = 4


def option_guards(option: Record) -> bool:
    """An option other than `unguardable` and `not-now` whose id or label names a refusal, check or test."""
    identity = option.text("id")
    return identity not in EXCLUDED and bool(GUARD_WORDS.search(f"{identity} {option.text('label')}"))


def option_unguardable(option: Record) -> bool:
    """The option `unguardable` with a label of at least a few words: the reason, not the bare id."""
    return option.text("id") == UNGUARDABLE and len(option.text("label").split()) >= MIN_REASON_WORDS


def guarded_pains(snapshot: Snapshot) -> set[str]:
    guarded = set()
    for address, entry in snapshot.entries.items():
        if entry.text("kind") != "decision":
            continue
        content = effective_content(snapshot, address)
        cited = Record(parse_fields(content, "decision")) if isinstance(content, dict) else entry
        if any(option_guards(option) or option_unguardable(option) for option in entry.options()):
            guarded.update(cited.strings("because"))
    return guarded


def check_guards(snapshot: Snapshot) -> list[Finding]:
    guarded = guarded_pains(snapshot)
    return [
        Finding(
            Rule.GUARDLESS_PAIN,
            address,
            "cite it from a decision whose option names a guard (refusal, check or test) or `unguardable` with its reason",
            field_path="guard",
            snapshot=snapshot.context,
        )
        for address, entry in snapshot.entries.items()
        if entry.text("kind") == "pain" and address not in guarded
    ]
