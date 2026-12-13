"""Literal definition ownership and glossary substitutions in typed effective prose."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from itertools import combinations
from typing import TYPE_CHECKING

from ogy.v3.assignments import effective_content
from ogy.v3.links import Finding
from ogy.v3.model import COMMON, KINDS, SHAPES, Record, parse_fields
from ogy.v3.rules import Rule

if TYPE_CHECKING:
    from collections.abc import Iterator

    from ogy.v3.snapshot import Snapshot


def normalized(text: str) -> str:
    return unicodedata.normalize("NFC", unicodedata.normalize("NFC", text).casefold())


def word_character(character: str) -> bool:
    return character.isalnum() or character == "_" or unicodedata.category(character).startswith("M")


def contains_word(text: str, word: str) -> bool:
    text = normalized(text)
    return any(
        (match.start() == 0 or not word_character(text[match.start() - 1]))
        and (match.end() == len(text) or not word_character(text[match.end()]))
        for match in re.finditer(re.escape(word), text)
    )


@dataclass(frozen=True)
class Definition:
    subject: str
    text: str
    group: str


def prose(record: Record, shape: str, path: tuple[str | int, ...] = ()) -> Iterator[tuple[tuple[str | int, ...], str]]:
    """Visit declared prose only; references, identities, sources and substitutions are data."""
    fields = {**COMMON, **SHAPES[shape]} if shape in KINDS else SHAPES[shape]
    for key, form in fields.items():
        if key in {"kind", "src", "avoid", "runner", "chose"}:
            continue
        current = (*path, key)
        value = record.value(key)
        if form in {"text", "text?"} and isinstance(value, str):
            yield current, value
        elif form in SHAPES:
            yield from prose(record.child(key), form, current)
        elif form.startswith("list:"):
            for index, child in enumerate(record.records(key)):
                yield from prose(child, form[5:], (*current, child.text("id") if "id" in child.data else index))
        elif form.startswith("map:"):
            for identity, child in record.mapping(key).items():
                yield from prose(child, form[4:], (*current, identity))


def check_definitions(snapshot: Snapshot) -> list[Finding]:
    findings = []
    definitions: list[Definition] = []
    terms: list[Record] = []
    texts: list[tuple[str, tuple[str | int, ...], str]] = []
    for address, entry in sorted(snapshot.entries.items()):
        content = effective_content(snapshot, address)
        if not isinstance(content, dict):
            continue
        kind = entry.text("kind")
        if kind not in KINDS:
            continue
        active = Record(parse_fields(content, kind))
        texts.extend((address, path, text) for path, text in prose(active, kind))
        if kind == "term":
            terms.append(active)
            definitions.append(Definition(address, active.text("says"), "term"))
            definitions.extend(
                Definition(f"{address}#facts/{key}", fact.text("says"), "fact") for key, fact in active.mapping("facts").items()
            )
    for left, right in combinations(definitions, 2):
        if left.group == right.group and left.text.strip() and normalized(left.text).strip() == normalized(right.text).strip():
            findings.append(
                Finding(
                    Rule.DUPLICATE_DEFINITION,
                    left.subject,
                    f"compare definition owners {left.subject} and {right.subject}",
                    addresses=(right.subject,),
                    field_path="says",
                    snapshot=snapshot.context,
                )
            )
    for term in terms:
        for word in term.strings("avoid"):
            if not word.strip():
                continue
            matched_word = normalized(word)
            for address, path, text in texts:
                if contains_word(text, matched_word):
                    findings.append(
                        Finding(
                            Rule.AVOIDED_WORD,
                            address,
                            f"use {term.text('id')} instead of {word}",
                            addresses=(term.address,),
                            occurrence=(*path, "avoid", term.address, matched_word),
                            field_path=".".join(map(str, path)),
                            snapshot=snapshot.context,
                        )
                    )
    return findings
