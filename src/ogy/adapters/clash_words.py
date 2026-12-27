"""The words a clash is told in: entry and field names, values, who made each change and what an answer said."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from typing import TYPE_CHECKING

from ogy.effective.postponement import now, postponed_words
from ogy.entries.values import Value, is_missing
from ogy.events.history_writes import is_answer
from ogy.events.speaker import made_by, made_on, person

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from ogy.entries.fields import Path
    from ogy.entries.model import Record
    from ogy.storage.snapshot import Snapshot

OPERATIONS = {"put": "edit", "remove": "removal", "resolve": "settlement"}
NAME_WORDS = 3


def entry_title(address: str) -> str:
    return address.rsplit("/", 1)[-1].replace("-", " ").capitalize()


def short_name(says: str) -> str:
    """A description that is only a name ("Refund limit.") is what the entry is called; a sentence is not."""
    words = says.strip().removesuffix(".").split()
    if words[:1] and words[0].lower() in {"a", "an", "the"}:
        words = words[1:]
    name = " ".join(words)
    return name[:1].upper() + name[1:] if 0 < len(words) <= NAME_WORDS and not set(name) & set(",;:.!?") else ""


def short_date(text: str) -> str:
    """ "27 Dec", with the year only when it is another one and the time only when it is not midnight."""
    at = datetime.fromisoformat(text)
    day = f"{at.day} {at:%b}" + ("" if at.year == now().year else f" {at.year}")
    if at.time() == time(0):
        return day
    return f"{day} {at:%H:%M}" + ("" if at.utcoffset() in {None, timedelta(0)} else f"{at:%:z}")


def value_words(value: Value) -> str:
    if is_missing(value):
        return "removed"
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, dict) and set(value) == {"says"}:  # a part that only describes itself
        return value_words(value["says"])
    if isinstance(value, dict):
        return "; ".join(f"{name} {value_words(item)}" for name, item in value.items())
    if isinstance(value, list):
        return ", ".join(str(item["id"]) if isinstance(item, dict) and "id" in item else value_words(item) for item in value)
    return json.dumps(value, ensure_ascii=False)


def entry_words(value: Value) -> str:
    """A whole entry is known by what it says, not by every field."""
    if isinstance(value, dict) and value.get("says"):
        return value_words(value["says"])
    return value_words(value)


@dataclass(frozen=True)
class Telling:
    """One base as it is told to a person: its entries, its events and who committed each."""

    snapshot: Snapshot
    authors: Mapping[str, str]

    def event(self, key: str) -> Record:
        return self.snapshot.history.events[key]

    def in_order(self, keys: Iterable[str]) -> list[str]:
        """Oldest first."""
        return sorted(keys, key=lambda key: (self.event(key).text("at"), key))

    def title(self, address: str, path: Path) -> str:
        """The entry's name; a field other than the value is named after it."""
        entry = self.snapshot.entries.get(address)
        # A description that is itself in question names nothing.
        named = short_name(entry.text("says")) if entry is not None and path[:1] != ("says",) and entry.has("says") else ""
        name = named or entry_title(address)
        if path in {(), ("value",)}:
            return name
        return f"{name}, {' / '.join('description' if part == 'says' else part for part in path)}"

    def the(self, address: str, path: Path) -> str:
        title = self.title(address, path)
        return f"the {title[0].lower()}{title[1:]}"

    def postponed(self, event: Record) -> str:
        words = postponed_words(event)
        return words.replace(event.text("until"), short_date(event.text("until"))) if event.has("until") else words

    def name(self, key: str) -> str:
        return made_by(self.event(key), self.authors.get(key))

    def day(self, key: str) -> str:
        return made_on(self.event(key), self.authors.get(key))

    def said(self, key: str) -> str:
        event = self.event(key)
        return " ".join(event.text("said").split()) if event.has("said") else ""

    def question(self, decision: str) -> str:
        entry = self.snapshot.entries.get(decision)
        return " ".join(entry.text("says").split()) if entry is not None else entry_title(decision)

    def label(self, key: str) -> str:
        """What the answer chose, in the words of its card; a postponement says so, with or without a leaning."""
        event = self.event(key)
        choice = event.child("choice")
        if not choice.text("option"):
            return self.postponed(event)
        chosen = self.snapshot.history.reviewed_option(event, self.snapshot.entries)
        words = " ".join((chosen.text("label") or chosen.text("says") or choice.text("option")).split())
        fills = choice.value("fills")
        if isinstance(fills, dict) and fills:
            words += f" with {', '.join(f'{name} {value_words(value)}' for name, value in fills.items())}"
        return f"{words}, {self.postponed(event)}" if event.text("condition") == "pending" else words

    def answered(self, key: str) -> str:
        """Whose answer it is, to start a sentence with."""
        if name := person(self.event(key), self.authors.get(key)):
            return f'{name}\'s answer "{self.label(key)}"'
        return f'The answer "{self.label(key)}" by {self.name(key)}'

    def held_by(self, key: str) -> str:
        """One holder of a value among several: who, when, and their words or what they did."""
        said = self.said(key)
        how = f' "{said}"' if said else f", {OPERATIONS.get(self.event(key).text('operation'), 'answer')}"
        return f"{self.name(key)} {self.day(key)}{how}"

    def wrote(self, key: str) -> str:
        """The one holder of a value."""
        event = self.event(key)
        if is_answer(event):
            return f'{self.name(key)} answered "{self.question(event.child("choice").text("decision"))}": {self.label(key)}'
        return f"{self.name(key)}, {OPERATIONS.get(event.text('operation'), 'answer')}, {self.day(key)}"
