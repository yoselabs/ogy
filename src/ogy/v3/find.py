"""Search by words or stable ids across live entries, removed entries and recorded answers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ogy.v3.assignments import effective_answers
from ogy.v3.identities import collision_key
from ogy.v3.model import record_data
from ogy.v3.qualified_ids import part_address
from ogy.v3.reservations import retirements

if TYPE_CHECKING:
    from collections.abc import Iterable

    from ogy.v3.model import Record, Value
    from ogy.v3.snapshot import Snapshot

ORDER = {"current": 0, "removed": 1, "answer": 2}


@dataclass(frozen=True)
class Hit:
    status: str
    address: str
    text: str
    detail: str = ""

    def line(self) -> str:
        """One line per hit: authored text may span lines, so whitespace collapses."""
        text = " ".join(f"{self.status}: {self.address}: {self.text}".split())
        return text + (f" | {' '.join(self.detail.split())}" if self.detail else "")


NAMED = frozenset({"facts", "states", "sets"})


def strings(value: Value, *, named: bool = False) -> Iterable[str]:
    """Authored text and the names an author chose (facts, states, effect targets); never the schema's own field names."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            if named:
                yield key
            yield from strings(item, named=key in NAMED)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item, named=named)


def summary(data: dict[str, Value], words: tuple[str, ...]) -> str:
    """The entry's says; without one, the first authored text that matched."""
    says = data.get("says")
    if isinstance(says, str) and says:
        return says
    return next((text for text in strings(data) if matches(words, text)), "(no says)")


def matches(words: tuple[str, ...], *texts: str) -> bool:
    haystack = "\n".join(texts).casefold()
    return all(word.casefold() in haystack for word in words)


def side(event: Record, name: str) -> dict[str, Value]:
    value = event.value(name)
    return value if isinstance(value, dict) else {}


def removed_entries(snapshot: Snapshot) -> list[tuple[str, str, dict[str, Value], set[str]]]:
    """Entries any effective event retired as a whole: (event, address, old content, qualified part addresses)."""
    found = []
    for key, address, old, retired in retirements(snapshot.history, snapshot.entries):
        if ("entries", collision_key(address.partition("/")[2])) in retired:
            found.append((key, address, old, {part_address(*item) for item in retired if item[0] != "entries"}))
    return sorted(found)


def search(snapshot: Snapshot, words: tuple[str, ...]) -> list[Hit]:
    hits = []
    for address, entry in snapshot.entries.items():
        parts = [subject for subject in snapshot.subjects if subject.startswith(f"{address}#")]
        if matches(words, address, *parts, *strings(record_data(entry))):
            hits.append(Hit("current", address, summary(record_data(entry), words)))
    for key, address, old, parts in removed_entries(snapshot):
        event = snapshot.history.events[key]
        if matches(words, address, key, event.text("reason"), *sorted(parts), *strings(old)):
            detail = f"retired {event.text('at')} by {event.text('by')} ({event.text('operation')}): {event.text('reason')} (event {key})"
            hits.append(Hit("removed", address, summary(old, words), detail))
    effective = {answer.id for answer in effective_answers(snapshot)}
    for key, event in snapshot.history.events.items():
        if event.text("operation") != "answer":
            continue
        choice = side(event, "choice")
        decision, option = str(choice.get("decision", "")), str(choice.get("option", ""))
        said, note = event.text("said"), event.text("note")
        if matches(words, decision, option, said, note, key):
            state = "pending" if event.text("condition") == "pending" else "effective" if key in effective else "not effective"
            detail = f"option {option} ({state}, {event.text('at')}, by {event.text('by')}, event {key})" + (
                f" note: {note}" if note else ""
            )
            hits.append(Hit("answer", decision, said, detail))
    return sorted(hits, key=lambda hit: (ORDER[hit.status], hit.address, hit.detail))


def render(hits: list[Hit]) -> str:
    return "\n".join(hit.line() for hit in hits) + "\n" if hits else "no hits\n"
