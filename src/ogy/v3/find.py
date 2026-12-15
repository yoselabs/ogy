"""Search by words or stable ids across live entries, removed entries and recorded answers."""

from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass
from typing import TYPE_CHECKING

from ogy.v3.history_events import address_key
from ogy.v3.model import record_data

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
        return f"{self.status}: {self.address}: {self.text}" + (f" | {self.detail}" if self.detail else "")


def strings(value: Value) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def matches(words: tuple[str, ...], *texts: str) -> bool:
    haystack = "\n".join(texts).casefold()
    return all(word.casefold() in haystack for word in words)


def side(event: Record, name: str) -> dict[str, Value]:
    value = event.value(name)
    return value if isinstance(value, dict) else {}


def removed_entries(snapshot: Snapshot) -> dict[str, tuple[str, Record]]:
    """Whole-entry removals, latest first per address, for entries that are no longer live."""
    found: dict[str, tuple[str, Record]] = {}
    for key, event in sorted(snapshot.history.events.items(), key=lambda item: (item[1].text("at"), item[0])):
        if event.text("operation") != "remove":
            continue
        before, after = side(event, "before"), side(event, "after")
        for address, ref in before.items():
            if ref is not None and after.get(address) is None and address_key(address) and address not in snapshot.entries:
                found[address] = (key, event)
    return found


def search(snapshot: Snapshot, words: tuple[str, ...]) -> list[Hit]:
    hits = [
        Hit("current", address, entry.text("says"))
        for address, entry in snapshot.entries.items()
        if matches(words, address, *strings(record_data(entry)))
    ]
    for address, (key, event) in removed_entries(snapshot).items():
        ref = side(event, "before").get(address)
        data: dict[str, Value] = {}
        if isinstance(ref, str):
            with suppress(ValueError):
                data = snapshot.history.resolve(address, ref, snapshot.entries)
        if matches(words, address, *strings(data)):
            says = data.get("says")
            detail = f"removed {event.text('at')} by {event.text('by')}: {event.text('reason')} (event {key})"
            hits.append(Hit("removed", address, says if isinstance(says, str) else "content unavailable", detail))
    for key, event in snapshot.history.events.items():
        if event.text("operation") != "answer":
            continue
        choice = side(event, "choice")
        decision, option = str(choice.get("decision", "")), str(choice.get("option", ""))
        said = event.text("said")
        if matches(words, decision, option, said, event.text("note")):
            detail = f"option {option} ({event.text('condition')}, {event.text('at')}, event {key})"
            hits.append(Hit("answer", decision, said, detail))
    return sorted(hits, key=lambda hit: (ORDER[hit.status], hit.address, hit.detail))


def render(hits: list[Hit]) -> str:
    return "\n".join(hit.line() for hit in hits) + "\n" if hits else "no hits\n"
