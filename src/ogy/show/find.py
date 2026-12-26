"""Search by words or stable ids across live entries, removed entries and recorded answers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ogy.effective.agreement import subject_agreement
from ogy.effective.assignments import answer_states
from ogy.effective.postponement import postponed_words
from ogy.entries.forks import fork_lines, implicated
from ogy.entries.identities import collision_key
from ogy.entries.model import record_data
from ogy.entries.qualified_ids import entry_keys, part_address, retired_keys
from ogy.entries.schema import IDENTITY
from ogy.events.reservations import retirements, transitions
from ogy.events.speaker import display_name

if TYPE_CHECKING:
    from collections.abc import Iterable

    from ogy.entries.model import Record, Value
    from ogy.storage.snapshot import Snapshot

ORDER = {"current": 0, "removed": 1, "removed part": 2, "earlier": 3, "answer": 4}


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
            yield from strings(item, named=not named and key in NAMED)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item, named=named)


def summary(data: dict[str, Value], words: tuple[str, ...]) -> str:
    """The entry's says; without one, the first authored text that matched."""
    says = data.get("says")
    if isinstance(says, str) and says.strip():
        return says
    authored = [text for text in strings({key: value for key, value in data.items() if key not in IDENTITY}) if text.strip()]
    return next(
        (text for text in authored if any(word.casefold() in text.casefold() for word in words)), authored[0] if authored else "(no says)"
    )


def matches(words: tuple[str, ...], *texts: str) -> bool:
    haystack = "\n".join(texts).casefold()
    return all(word.casefold() in haystack for word in words)


def side(event: Record, name: str) -> dict[str, Value]:
    value = event.value(name)
    return value if isinstance(value, dict) else {}


def parts_of(address: str, data: dict[str, Value]) -> set[str]:
    """Qualified addresses of the entry's parts, from the one identity calculation."""
    return {part_address(*key) for key in entry_keys(address, data) if key[0] != "entries"}


def removed_entries(snapshot: Snapshot) -> list[tuple[str, str, dict[str, Value]]]:
    """Entries out of the base that an effective event retired as a whole, each once, as it last was: (event, address, old content)."""
    out = {collision_key(name) for name in snapshot.reserved_ids}  # one that was brought back is not listed
    last: dict[str, tuple[str, str, dict[str, Value]]] = {}
    for key, address, old, retired in retirements(snapshot.history, snapshot.entries):
        identity = collision_key(address.partition("/")[2])
        if ("entries", identity) in retired and identity in out:
            at = snapshot.history.events[key].text("at")
            if address not in last or (at, key) > last[address][:2]:
                last[address] = at, key, old
    return sorted((key, address, old) for address, (_, key, old) in last.items())


def content_texts(address: str, data: dict[str, Value]) -> list[str]:
    return [address, *sorted(parts_of(address, data)), *strings(data)]


def earlier_wordings(snapshot: Snapshot, words: tuple[str, ...]) -> list[Hit]:
    """Live entries found by what an effective event took out of them: a retired part (`removed part`) or replaced wording (`earlier`).

    A transition is credited only when the whole query matched the content before it, no longer matches the content after it and
    does not match the live entry; an event's own metadata, or text it left in place, credits it with nothing."""
    hits = []
    for key, address, old, new in transitions(snapshot.history, snapshot.entries):
        entry = snapshot.entries.get(address)
        if entry is None or new is None:
            continue
        before, after = content_texts(address, old), content_texts(address, new)
        if not matches(words, *before) or matches(words, *after) or matches(words, *content_texts(address, record_data(entry))):
            continue
        gone = sorted(part_address(*part) for part in retired_keys(address, old, new))
        vanished = [word for word in words if not matches((word,), *after)]
        part = any(matches((word,), *gone) for word in vanished)
        event = snapshot.history.events[key]
        what = f"retired {', '.join(gone)}" if part else "replaced"
        why = event.text("reason") or event.text("said") or event.text("note")
        detail = f"{what} {event.text('at')} by {display_name(event)} ({event.text('operation')}): {why} (event {key})"
        hits.append(Hit("removed part" if part else "earlier", address, summary(old, words), detail))
    return hits


def search(snapshot: Snapshot, words: tuple[str, ...]) -> list[Hit]:
    hits = []
    for address, entry in snapshot.entries.items():
        data = record_data(entry)
        if matches(words, address, *sorted(parts_of(address, data)), *strings(data)):
            detail = "; ".join(fork_lines(snapshot)) if address in implicated(snapshot)[0] else ""
            detail += subject_agreement(snapshot, address).replace(" | ", "; " if detail else "", 1)
            hits.append(Hit("current", address, summary(data, words), detail))
    for key, address, old in removed_entries(snapshot):
        event = snapshot.history.events[key]
        why = event.text("reason") or event.text("said") or event.text("note")  # an answer explains itself by its paraphrase
        if matches(words, address, key, why, *sorted(parts_of(address, old)), *strings(old)):
            detail = f"retired {event.text('at')} by {display_name(event)} ({event.text('operation')}): {why} (event {key})"
            hits.append(Hit("removed", address, summary(old, words), detail))
    hits.extend(earlier_wordings(snapshot, words))
    state_of = answer_states(snapshot)
    for key, event in snapshot.history.events.items():
        if event.text("operation") != "answer":
            continue
        choice = side(event, "choice")
        decision, option = str(choice.get("decision", "")), str(choice.get("option", ""))
        said, note = event.text("said"), event.text("note")
        if matches(words, decision, option, said, note, key):
            raw = state_of(key)
            state = raw.replace("superseded", "not effective").replace("pending", postponed_words(event))
            if event.text("condition") == "pending" and raw != "pending":
                state += f"; {postponed_words(event)} (superseded)"
            named = f"option {option} " if option else ""
            traced = "" if raw == "in a clash" else f", event {key}"
            detail = f"{named}({state}, {event.text('at')}, by {display_name(event)}{traced})" + (f" note: {note}" if note else "")
            hits.append(Hit("answer", decision, said, detail))
    return sorted(hits, key=lambda hit: (ORDER[hit.status], hit.address, hit.detail))


def render(hits: list[Hit]) -> str:
    return "\n".join(hit.line() for hit in hits) + "\n" if hits else "no hits\n"
