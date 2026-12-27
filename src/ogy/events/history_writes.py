"""One change is one event's effect on one field of one entry. This is what each event wrote, a resolve's choices included."""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import partial
from typing import TYPE_CHECKING, NamedTuple, cast

from ogy.entries.field_fills import bind_options
from ogy.entries.fields import Path, changed_values, same_field_changed
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Record, literal_data, record_data, same_literal
from ogy.entries.values import Unresolved, Value, is_missing

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Mapping

CARD: Path = ("#answer",)  # the answer a decision holds: no entry content, one field all the same
OPTIONS: Path = ("options",)


class Write(NamedTuple):
    event: str
    path: Path
    value: Value
    changed: bool = True  # an answer that confirms a value holds it without altering it
    originals: tuple[str, ...] = ()  # the events that wrote the value: a resolve restates those its choice kept
    needs: str = ""  # the option an answer chose: its decision must go on offering it
    settlement: tuple[str, ...] = ()  # what a resolve set aside here: two that agree are no clash
    answer: Callable[[], str] | None = None  # which answer an answer's write is part of (`same_answer`), asked only of a pair


@dataclass
class Ledger:
    """The retained history as the merge rules read it."""

    events: Mapping[str, Record]
    ancestors: Mapping[str, frozenset[str]]  # each event with everything it follows
    images: Callable[[str, str], Value]  # (entry address, fingerprint) -> that version
    held: Callable[[str, str], dict[Path, Value]]  # (answer event, address) -> the fields its option holds there
    memo: dict[object, object] = field(default_factory=dict)

    def version(self, key: str, target: str, side: str) -> Value:
        ref = self.events[key].child(side).value(target)
        return self.images(target, ref) if isinstance(ref, str) else Unresolved.MISSING

    def same(self, key: str) -> str:
        """`same_answer` of a stored answer, over the option as its author was shown it."""
        found = self.memo.get(("same", key))
        if found is None:
            event = self.events[key]
            shown = self.version(key, event.child("choice").text("decision"), "before")
            found = self.memo[("same", key)] = same_answer(event, bound_option(event, Record(shown) if isinstance(shown, dict) else None))
        return cast("str", found)


def bound_option(event: Record, decision: Record | None) -> Record:
    """The option the answer chose on `decision`, its fills bound; empty when there is none to read."""
    choice = event.child("choice")
    if decision is None:
        return Record({})
    options = bind_options(decision, record_data(choice.child("fills")))
    return next((option for option in options if option.text("id") == choice.text("option")), Record({}))


def at(value: Value, path: Path) -> Value:
    for name in path:
        if not isinstance(value, dict) or name not in value:
            return Unresolved.MISSING
        value = value[name]
    return value


def assigned(value: Value, path: Path, new: Value) -> Value:
    """`value` with `path` holding `new`; a missing `new` takes the field away."""
    if not path:
        return new
    head, rest = path[0], path[1:]
    if not isinstance(value, dict):
        if is_missing(new):
            return value
        value = {}
    child = assigned(value.get(head, Unresolved.MISSING), rest, new)
    result = dict(value)
    if is_missing(child) or (is_missing(new) and child == {}):  # the last member taken away takes its mapping along
        result.pop(head, None)
    else:
        result[head] = child
    return result


def related(left: Path, right: Path) -> bool:
    shorter, longer = sorted((left, right), key=len)
    return longer[: len(shorter)] == shorter


def lifted(path: Path, before: Value) -> Path:
    """The topmost mapping `path` sits in that `before` did not have: what an addition as a whole put there."""
    return next((path[:size] for size in range(1, len(path)) if is_missing(at(before, path[:size]))), path)


def reduced(changes: Mapping[Path, Value]) -> dict[Path, Value]:
    """The changed fields without the mappings around them: a removed or replaced mapping is one field, an added one its members."""
    result = {}
    for path, value in changes.items():
        above = [changes[path[:size]] for size in range(len(path)) if path[:size] in changes]
        if any(not isinstance(item, dict) for item in above):
            continue
        if isinstance(value, dict) and not value and any(other != path and other[: len(path)] == path for other in changes):
            continue
        result[path] = value
    return result


def in_chain(event: Record, target: str) -> bool:
    """Whether this event is part of the entry's content: it holds a base there, or it changed it."""
    before, after = event.child("before").value(target), event.child("after").value(target)
    return target in event.child("base").data or before != after


def option_ids(value: Value) -> set[str]:
    return {str(item.get("id")) for item in value if isinstance(item, dict)} if isinstance(value, list) else set()


def overlap(left: Write, right: Write) -> bool:
    """Whether two changes made apart are one question to the owner."""
    for held, other in ((left, right), (right, left)):
        if held.needs:
            return not other.needs and other.path == OPTIONS and held.needs not in option_ids(other.value)
    if (left.path == CARD) != (right.path == CARD):
        return False
    # A settlement that chose a whole part chose everything inside it: the part is written back over a change it did not see.
    for held, other in ((left, right), (right, left)):
        if held.settlement and isinstance(held.value, dict) and other.path[: len(held.path)] == held.path:
            return True
    return same_field_changed({left.path: left.value}, {right.path: right.value})


def agreed(left: Write, right: Write) -> bool:
    """Whether two changes made apart are one: settlements that chose alike, or one answer given twice."""
    if left.answer and right.answer:
        return same_literal(left.value, right.value) and left.answer() == right.answer()
    return bool(left.settlement and right.settlement) and same_literal(left.value, right.value) and left.settlement == right.settlement


def is_answer(event: Record) -> bool:
    return event.text("operation") == "answer" and event.text("condition") != "pending"


def card_value(event: Record) -> Value:
    choice = event.child("choice")
    fills = choice.value("fills")
    value: dict[str, Value] = {"option": choice.text("option"), "fills": fills if isinstance(fills, dict) else {}}
    if event.has("until"):  # two postponements differ by their date, with or without a leaning
        value["until"] = event.value("until")
    return value


def same_answer(event: Record, option: Record) -> str:
    """Equal for two answers that are one answer given twice (decision/same-answer-twice): the card, the option, its fills and
    date, and the option itself as each person was shown it."""
    card = event.child("choice").text("decision")
    return fingerprint([card, event.text("condition"), literal_data(card_value(event)), literal_data(record_data(option))])


def counting_order(event: Record, key: str) -> tuple[bool, str, str]:
    """Which of one answer given twice is the counted one: a person's before an agent's, then the oldest."""
    return event.text("by") != "owner", event.text("at"), key


def legacy(event: Record) -> bool:
    """A resolve stored before the choices: it kept one line, and set every change of the other events aside."""
    return "keep" in event.child("resolve").data


def choices_of(event: Record) -> list[Record]:
    return event.child("resolve").records("choices")


def field_path(choice: Record) -> Path:
    return tuple(choice.strings("field"))


def chosen_option(choice: Record) -> Record:
    return next(option for option in choice.records("shown") if option.text("id") == choice.text("chosen"))


def option_value(option: Record) -> Value:
    return option.data.get("value", Unresolved.MISSING)


def assignments(ledger: Ledger, key: str, target: str) -> list[tuple[Path, Value]]:
    """What a resolve wrote on `target`."""
    event = ledger.events[key]
    if not legacy(event):
        return [
            (field_path(choice), option_value(chosen_option(choice))) for choice in choices_of(event) if choice.text("target") == target
        ]
    after = ledger.version(key, target, "after")
    changed: dict[Path, Value] = {}
    for name in event.child("resolve").strings("discarded"):
        if target in ledger.events[name].child("base").data:
            changed |= reduced(changed_values(ledger.version(name, target, "before"), ledger.version(name, target, "after")))
    result: list[tuple[Path, Value]] = [(path, at(after, path)) for path in sorted(changed)]
    decision = [
        name
        for name in ledger.ancestors[event.child("resolve").text("keep")]
        if is_answer(ledger.events[name]) and ledger.events[name].child("choice").text("decision") == target
    ]
    if any(ledger.events[name].child("choice").text("decision") == target for name in event.child("resolve").strings("discarded")):
        latest = max(decision, key=lambda name: (len(ledger.ancestors[name]), name), default="")
        result.append((CARD, card_value(ledger.events[latest]) if latest else Unresolved.MISSING))
    return result


def resolve_writes(ledger: Ledger, key: str, target: str) -> list[Write]:
    event = ledger.events[key]
    if legacy(event):
        keep = event.child("resolve").text("keep")
        gone = event.child("resolve").strings("discarded")
        return [Write(key, path, value, originals=(keep,), settlement=tuple(gone)) for path, value in assignments(ledger, key, target)]
    result = []
    for choice in choices_of(event):
        if choice.text("target") == target:
            option = chosen_option(choice)
            result.append(
                Write(
                    key,
                    field_path(choice),
                    option_value(option),
                    originals=tuple(option.strings("events")),
                    settlement=("settled", *choice.strings("set_aside")),
                )
            )
    return result


def event_writes(ledger: Ledger, key: str, target: str) -> list[Write]:
    """Every field of `target` this event wrote, confirmed or chose."""
    found = ledger.memo.get((key, target))
    if found is None:
        found = ledger.memo[(key, target)] = read_writes(ledger, key, target)
    return cast("list[Write]", found)


def read_writes(ledger: Ledger, key: str, target: str) -> list[Write]:
    event = ledger.events[key]
    if event.text("operation") == "resolve":
        return resolve_writes(ledger, key, target) if target in event.child("before").data else []
    if target not in event.child("before").data:
        return []
    answer = is_answer(event)
    part_of = partial(ledger.same, key) if event.text("operation") == "answer" else None
    # A pending answer holds nothing yet, but it is what the owner said to the card: apart from another answer, the owner picks.
    deciding = event.text("operation") == "answer" and event.child("choice").text("decision") == target
    result = [Write(key, CARD, card_value(event), originals=(key,), answer=part_of)] if deciding else []
    changes: dict[Path, Value] = {}
    if in_chain(event, target):
        changes = reduced(changed_values(ledger.version(key, target, "before"), ledger.version(key, target, "after")))
        result += [Write(key, path, value, originals=(key,), answer=part_of) for path, value in sorted(changes.items())]
        if answer:
            result += [
                Write(key, path, value, changed=False, originals=(key,), answer=part_of)
                for path, value in sorted(ledger.held(key, target).items())
                if not any(related(path, other) for other in changes)
            ]
    if deciding:
        options = at(ledger.version(key, target, "before"), OPTIONS)
        option = event.child("choice").text("option")
        if option in option_ids(options):
            result.append(Write(key, OPTIONS, options, changed=False, originals=(key,), needs=option))
    return result


def restated(ledger: Ledger, writes: list[Write]) -> list[Write]:
    """A confirmation of a value an earlier event changed carries that change: against what was made apart it counts as one."""
    changes = [write for write in writes if write.changed]
    return [
        write._replace(changed=True)
        if not write.changed
        and any(
            other.event in ledger.ancestors[write.event] and other.path == write.path and same_literal(other.value, write.value)
            for other in changes
        )
        else write
        for write in writes
    ]


def covered(ledger: Ledger, write: Write, writes: Collection[Write]) -> bool:
    """Whether a later event wrote over the whole field."""
    return any(
        other.event != write.event
        and write.event in ledger.ancestors[other.event]
        and not other.needs
        and (other.path == CARD) == (write.path == CARD)
        and write.path[: len(other.path)] == other.path
        for other in writes
    )
