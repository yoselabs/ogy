from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.check.reasons import constitutional
from ogy.effective.agreement import agreement_text
from ogy.effective.assignments import effective_answers, pending_answers
from ogy.effective.links import Finding
from ogy.effective.postponement import postponed_words
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import record_data
from ogy.entries.rules import Rule

if TYPE_CHECKING:
    from ogy.storage.snapshot import Snapshot

MAX_CONTEXT_WORDS = 2000
MAX_CONSTITUTION_WORDS = 340
WORK_PLACEHOLDER = "none: 0"


def section(title: str, lines: list[str]) -> str:
    return f"{title}:\n" + "".join(f"  {line}\n" for line in lines or ["none"])


def context_text(snapshot: Snapshot, work_line: str) -> str:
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
        words = postponed_words(snapshot.history.events.get(answer.id))
        leaning = answer.option.text("label") or answer.option.text("id")
        chosen.setdefault(answer.decision, []).append(f"{words}: {leaning}" if leaning else words)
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


def constitution_words(snapshot: Snapshot) -> int:
    entry = snapshot.entries.get(snapshot.context.constitution)
    sentences = [entry.text("says")] if entry else []
    sentences += [item.text("says") for item in snapshot.entries.values() if constitutional(snapshot, item)]
    return sum(len(sentence.split()) for sentence in sentences)


def check_constitution_budget(snapshot: Snapshot) -> list[Finding]:
    words = constitution_words(snapshot)
    if words <= MAX_CONSTITUTION_WORDS:
        return []
    return [
        Finding(
            Rule.CONSTITUTION_BUDGET,
            snapshot.context.constitution,
            f"the constitution's sentences are {words} words, over the budget of {MAX_CONSTITUTION_WORDS}; cut or merge principles",
            occurrence=("constitution-budget",),
            snapshot=snapshot.context,
        )
    ]
