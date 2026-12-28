from __future__ import annotations

import re
from functools import cache
from importlib.resources import files
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from ogy.effective.links import Finding
from ogy.entries.model import KINDS
from ogy.entries.rules import Rule

if TYPE_CHECKING:
    from ogy.entries.batch import BatchMember
    from ogy.entries.model import Record
    from ogy.storage.snapshot import Snapshot

MAX_WORDS = 25
SENTENCE_END = re.compile(r"(?<=[.?!])\s+(?=[A-Z(`\d])")
BACKTICKED = re.compile(r"`[^`]*`")
SECOND_TEXT = re.compile(r"(?:—|--|-)\s*Merged\s+\w+\s*:|\bMerged\s+(?:rule|principle|term)\s*:")
ADDRESS = re.compile(rf"\b(?:{'|'.join(sorted(KINDS))})/[\w#.-]+")
PATH = re.compile(r"\b(?:src|tests|docs|evals|skills)/[\w./-]+|\b[\w-]+\.(?:py|ya?ml|md|json|toml|txt)\b")
COMMAND = re.compile(
    r"\b(?:just|uv|git|bd|ogy)\s+--?[\w-]+|\bjust\s+(?:ogy|check|test|install|arch)\b|\bogy\s+(?:put|answer|check|review)\b"
)


class Text(NamedTuple):
    address: str
    path: str
    text: str
    question: bool


def sentences(text: str) -> list[str]:
    masked = BACKTICKED.sub(lambda hit: "x" * len(hit[0]), text.strip())
    cuts = [0, *(hit.end() for hit in SENTENCE_END.finditer(masked)), len(text.strip())]
    return [text.strip()[start:end] for start, end in pairwise(cuts)]


def problems(text: str, *, question: bool) -> list[str]:
    found = []
    parts = sentences(text)
    if question and SECOND_TEXT.search(text):
        found.append("carries a second text (a question is one sentence; the rule goes on the entry the option sets)")
    if len(parts) > 1:
        found.append(f"is {len(parts)} sentences, not one")
    if any(len(part.split()) > MAX_WORDS for part in parts):
        found.append(f"has a sentence over {MAX_WORDS} words")
    first = parts[0]
    if "`" in first or ADDRESS.search(first) or PATH.search(first) or COMMAND.search(first):
        found.append("holds an id, address, file path, command or backticked name in its first sentence")
    return found


def texts(address: str, entry: Record) -> list[Text]:
    if entry.text("kind") != "decision":
        return []
    result = [Text(address, "says", entry.text("says"), question=True)] if entry.text("says") else []
    result.extend(
        Text(address, f"options.{option.text('id')}.label", option.text("label"), question=False)
        for option in entry.options()
        if option.text("label")
    )
    return result


def finding(rule: Rule, item: Text, problem: str, snapshot: Snapshot) -> Finding:
    kind = "question" if item.question else f"option label {item.path.split('.')[1]}"
    return Finding(rule, item.address, f"{kind} {problem}", field_path=item.path, snapshot=snapshot.context)


def check_lean_language(snapshot: Snapshot) -> list[Finding]:
    return [
        finding(Rule.LEAN_TEXT, item, problem, snapshot)
        for address, entry in snapshot.entries.items()
        for item in texts(address, entry)
        for problem in problems(item.text, question=item.question)
    ]


def changed(source: Snapshot, candidate: Snapshot, members: tuple[BatchMember, ...]) -> list[Text]:
    result: list[Text] = []
    for member in members:
        if member.operation not in {"create", "patch"} or member.address not in candidate.entries:
            continue
        old = source.entries.get(member.address)
        before = {(item.path, item.text) for item in texts(member.address, old)} if old else set()
        result.extend(item for item in texts(member.address, candidate.entries[member.address]) if (item.path, item.text) not in before)
    return result


def refuse_lean_language(source: Snapshot, candidate: Snapshot, members: tuple[BatchMember, ...]) -> list[Finding]:
    return [
        finding(Rule.LEAN_WRITE, item, problem, candidate)
        for item in changed(source, candidate, members)
        for problem in problems(item.text, question=item.question)
    ]


@cache
def filler_phrases() -> tuple[str, ...]:
    lines = files("ogy").joinpath("filler_phrases.txt").read_text().splitlines()
    return tuple(line.strip().lower() for line in lines if line.strip())


def filler_hints(source: Snapshot, candidate: Snapshot, members: tuple[BatchMember, ...]) -> list[Finding]:
    return [
        finding(Rule.FILLER_PHRASE, item, f"holds the filler phrase '{phrase}'; cut it", candidate)
        for item in changed(source, candidate, members)
        for phrase in filler_phrases()
        if re.search(rf"\b{re.escape(phrase)}\b", item.text.lower())
    ]
