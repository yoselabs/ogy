"""The opening context and its size (decision/context-reading-is-bounded): `show --view context` prints it, `check` bounds its words.

One count of the whole printed text (constitution, principles, glossary, work line); the work line is counted as a fixed
placeholder so the check never needs the check it is part of."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.agreement import agreement_text
from ogy.assignments import effective_answers, pending_answers
from ogy.fingerprints import fingerprint
from ogy.links import Finding
from ogy.model import record_data
from ogy.reasons import constitutional
from ogy.rules import Rule

if TYPE_CHECKING:
    from ogy.snapshot import Snapshot

MAX_CONTEXT_WORDS = 2000  # the real context was 1918 words on 2026-12-20
WORK_PLACEHOLDER = "none: 0"


def section(title: str, lines: list[str]) -> str:
    return f"{title}:\n" + "".join(f"  {line}\n" for line in lines or ["none"])


def context_text(snapshot: Snapshot, work_line: str) -> str:
    """The constitution, the glossary and the work counts: what a builder needs before reading anything else."""
    address = snapshot.context.constitution
    entry = snapshot.entries.get(address)
    terms = [
        f"{name}: {item.text('says')}"
        + (f" (avoid: {', '.join(item.strings('avoid'))})" if item.strings("avoid") else "")
        + f"\n    Entry fingerprint: {fingerprint(record_data(item))}"
        for name, item in sorted(snapshot.entries.items())
        if item.text("kind") == "term"
    ]
    chosen: dict[str, list[str]] = {}
    for answer in effective_answers(snapshot):
        chosen.setdefault(answer.decision, []).append(answer.option.text("label") or answer.option.text("id"))
    for answer in pending_answers(snapshot):
        chosen.setdefault(answer.decision, []).append("pending: " + (answer.option.text("label") or answer.option.text("id")))
    principles = [
        f"{name}: {item.text('says')} ({'; '.join(sorted(chosen[name])) if name in chosen else 'unanswered'};"
        f" agreed by {agreement_text(snapshot, name)})"
        f"\n    Entry fingerprint: {fingerprint(record_data(item))}"
        for name, item in sorted(snapshot.entries.items())
        if constitutional(snapshot, item)
    ]
    return (
        f"constitution: {address}\n  {entry.text('says') if entry else 'not present'}\n"
        + (f"  Entry fingerprint: {fingerprint(record_data(entry))}\n" if entry else "")
        + section("principles", principles)
        + section("glossary", terms)
        + f"work (counts overlap): {work_line}\n"
    )


def context_words(snapshot: Snapshot) -> int:
    return len(context_text(snapshot, WORK_PLACEHOLDER).split())


def check_context_budget(snapshot: Snapshot) -> list[Finding]:
    """C13a repair when the whole opening context is over its word budget."""
    words = context_words(snapshot)
    if words <= MAX_CONTEXT_WORDS:
        return []
    return [
        Finding(
            Rule.CONTEXT_BUDGET,
            snapshot.context.constitution,
            f"the opening context is {words} words, over the budget of {MAX_CONTEXT_WORDS}; cut or merge principles and terms",
            occurrence=("context-budget",),
            snapshot=snapshot.context,
        )
    ]
