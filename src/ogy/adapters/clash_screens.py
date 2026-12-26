"""The question screen of a clash in plain words (docs/thoughts/settling-a-clash.md, section 1): every question with each value
written and who wrote it, and what stands without asking."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime
from itertools import combinations
from typing import TYPE_CHECKING

from ogy.adapters.clash_history import earlier_changes, reopenings, rivals
from ogy.adapters.clash_words import Telling, entry_words, value_words
from ogy.entries.fields import changed_values
from ogy.entries.model import Record
from ogy.entries.values import is_missing
from ogy.events.history_plan import carried_paths
from ogy.events.history_resolve import Pick, heads, record_of
from ogy.events.history_writes import CARD, at, in_chain, is_answer, reduced
from ogy.events.set_aside import set_aside
from ogy.events.speaker import in_session
from ogy.write.resolve import SAID_HOLE, WHERE_HOLE

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ogy.adapters.clash_history import Notes
    from ogy.entries.fields import Path
    from ogy.entries.values import Value
    from ogy.events.history_plan import Choice, Option
    from ogy.events.history_resolve import Clash

__all__ = ["asked"]

COUNTS = ("Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine")
WIDE = 40  # a longer value takes its own line, and who wrote it the next


@dataclass(frozen=True)
class Row:
    head: str
    details: tuple[str, ...] = ()
    trace: str = ""  # tells apart two rows that would read the same
    below: bool = False  # a sentence, not a value: what follows it goes under it, outside the column


def unit_of(telling: Telling, choice: Choice) -> str:
    entry = telling.snapshot.entries.get(choice.target)
    return entry.text("unit") if entry is not None and choice.path == ("value",) else ""


def with_unit(value: Value, unit: str) -> str:
    return f"{value_words(value)} {unit}" if unit and not is_missing(value) else value_words(value)


def traced(telling: Telling, keys: Sequence[str]) -> str:
    events = map(telling.event, keys)
    return ", ".join(f"{in_session(event)} at {datetime.fromisoformat(event.text('at')):%H:%M:%S}".strip() for event in events)


def laid_out(rows: Sequence[Row]) -> list[str]:
    """Each option as a letter, its value, and who wrote it in one column; rows that read alike are told apart."""
    read = [(row.head, row.details) for row in rows]
    rows = [
        replace(row, details=(f"{row.details[0]}, {row.trace}", *row.details[1:])) if row.trace and read.count(shown) > 1 else row
        for row, shown in zip(rows, read, strict=True)
    ]
    width = max((len(row.head) for row in rows if row.details and not row.below), default=0) + 3
    lines: list[str] = []
    for letter, row in zip("abcdefghijklmnopqrstuvwxyz", rows, strict=False):
        first = f"  {letter}. {row.head}"
        if not row.details:
            lines.append(first)
        elif row.below or width > WIDE:
            lines += [first, *(f"     {line}" for line in row.details)]
        else:
            lines.append(f"  {letter}. {row.head.ljust(width)}{row.details[0]}")
            lines += [f"{' ' * (width + 5)}{line}" for line in row.details[1:]]
    return lines


def carried_words(telling: Telling, clash: Clash, key: str) -> list[str]:
    """What else the answer changed."""
    lines: list[str] = []
    for target in sorted(telling.event(key).child("before").data):
        for path in carried_paths(clash.ledger, key, target):
            before = at(clash.ledger.version(key, target, "before"), path)
            after = at(clash.ledger.version(key, target, "after"), path)
            if is_missing(before):
                lines.append(f"this answer also added {telling.the(target, path)}: {value_words(after)}")
            elif is_missing(after):
                lines.append(f"this answer also removed {telling.the(target, path)}")
            else:
                lines.append(f"this answer also set {telling.the(target, path)}: {value_words(before)} -> {value_words(after)}")
    return lines


def card_row(telling: Telling, clash: Clash, choice: Choice, name: str, option: Option) -> Row:
    holders = telling.in_order(option.said_by)
    details: list[str] = []
    for key in holders:
        said = telling.said(key)
        details.append(f"{telling.name(key)}, {telling.day(key)}" + (f': "{said}"' if said else ""))
    # One letter for two people's same answer: what it also changed is said once.
    details += dict.fromkeys(line for key in holders for line in carried_words(telling, clash, key))
    for field in clash.choices:
        for card, picked, own in field.tied:
            back = field.option(own)
            if option.as_before and (card, picked) == (choice.id, name) and back is not None and back.as_before:
                value = "what it was: not there" if is_missing(back.value) else entry_words(back.value)
                details.append(f"{telling.the(field.target, field.path)} goes back to {value}")
        if field.tied or field.path == CARD or field.when:
            continue
        for key in option.events:
            held = clash.ledger.held(key, field.target)
            details += [
                f"counts only if question {field.id} keeps {value_words(value)}"
                for path, value in sorted(held.items())
                if path[: len(field.path)] == field.path
            ]
    if option.as_before:
        several = sum(not other.as_before for _, other in choice.options) > 2
        return Row(f"{'None of these' if several else 'Neither'}. The question is open again.", tuple(details), below=True)
    head = telling.label(holders[0]) if holders else "no answer"
    return Row(head, tuple(details), traced(telling, holders))


def aside_after(clash: Clash, choice: Choice, name: str) -> frozenset[str]:
    """What would be set aside with this option taken: the same rule that reads the settlement once it is written."""
    follows: list[Value] = [{"event": key, "target": target} for target in clash.targets for key in heads(clash.ledger, target)]
    taken: dict[str, Value] = {"operation": "resolve", "follows": follows, "resolve": {"choices": [record_of(choice, Pick(name, "-"))]}}
    return set_aside({**clash.ledger.events, "the choice": Record(taken, readonly=True)})


def at_stake(telling: Telling, choice: Choice) -> list[str]:
    """The answers this question decides about, in the order they were given."""
    named = {key for _, option in choice.options for key in (*option.events, *option.set_aside)}
    return telling.in_order(key for key in named if is_answer(telling.event(key)))


def counting(telling: Telling, clash: Clash, choice: Choice) -> dict[str, set[str]]:
    """Each option's letter to the answers at stake that count once it is taken."""
    stake = at_stake(telling, choice)
    return {name: set(stake) - aside_after(clash, choice, name) for name, _ in choice.options}


def one_each(telling: Telling, choice: Choice, counts: dict[str, set[str]]) -> bool:
    """The plain case, told once for all options: every value is its own question's answer, and only that one then counts."""
    valued = [option for _, option in choice.options if not option.as_before]
    cards = [{telling.event(key).child("choice").text("decision") for key in option.events} for option in valued]
    return (
        len(valued) > 1
        and all(option.events and all(is_answer(telling.event(key)) for key in option.events) for option in valued)
        and not any(left & right for left, right in combinations(cards, 2))
        and all(counts[name] == (set() if option.as_before else set(option.events)) for name, option in choice.options)
    )


def still_open(clash: Clash, key: str) -> str:
    """An answer a question about its card can still drop counts only if that question keeps it."""
    asked = [choice.id for choice in clash.choices if choice.path == CARD and any(key in option.events for _, option in choice.options)]
    return f", if question {asked[0]} keeps it" if asked else ""


def counting_words(telling: Telling, clash: Clash, stake: list[str], counted: set[str]) -> list[str]:
    lines: dict[str, None] = {}  # one person's same answer given twice reads once
    for key in stake:
        card = telling.event(key).child("choice").text("decision")
        if key in counted:
            lines[f"{telling.answered(key)} counts{still_open(clash, key)}"] = None
            continue
        open_again = not any(telling.event(other).child("choice").text("decision") == card for other in counted)
        lines[f"{telling.answered(key)} does not count" + (f'; "{telling.question(card)}" is open again' if open_again else "")] = None
    return list(lines)


def field_row(telling: Telling, clash: Clash, choice: Choice, option: Option) -> Row:
    head = value_words(option.value)
    holders = telling.in_order(option.events)
    if option.as_before:
        return Row("not there" if is_missing(option.value) else head, ("as before",))
    if not holders:
        return Row(head, ("kept by an earlier settlement",))
    told_before = earlier_changes(telling, clash, choice, holders)
    if len(holders) == 1:
        return Row(head, (telling.wrote(holders[0]), *told_before), traced(telling, holders))
    names = list(dict.fromkeys(telling.name(key) for key in holders))
    seen = clash.ledger.ancestors
    apart = all(left not in seen[right] and right not in seen[left] for left, right in combinations(holders, 2))
    alone = ", each alone" if apart and len(names) > 1 else ""
    each = "; ".join(telling.held_by(key) for key in holders)
    told = each if len(names) == 1 else f"{' and '.join(names)}{alone}: {each}"
    return Row(head, (told, *told_before), traced(telling, holders))


def whole_row(telling: Telling, option: Option) -> Row:
    """One way to have or not have an entry: keep it as Bob changed it, remove it as Alice did, as before."""
    holders = telling.in_order(option.events)
    gone = is_missing(option.value)
    says = () if gone or not holders else (entry_words(option.value),)
    if option.as_before:
        return Row("As before: there is no such entry" if gone else "As before", says)
    if not holders:
        return Row("Remove it" if gone else "Keep it", (*says, "kept by an earlier settlement"))
    names = " and ".join(dict.fromkeys(map(telling.name, holders)))
    head = f"Remove it as {names} did" if gone else f"Keep it as {names} changed it"
    return Row(head, (*says, *(telling.wrote(key) for key in holders)), traced(telling, holders))


def heading(telling: Telling, choice: Choice) -> str:
    if not choice.path:
        return f"{telling.title(choice.target, choice.path)}. Keep the entry or remove it?"
    unit = unit_of(telling, choice)
    title = telling.title(choice.target, choice.path) + (f", in {unit}" if unit else "")
    was = next((option.value for _, option in choice.options if option.as_before), None)
    before = "" if was is None else " It was not there." if is_missing(was) else f" It was {value_words(was)}."
    holders = {key for _, option in choice.options for key in option.events}
    if len(holders) < 2:
        return f"{title}.{before} Changes to it never met."
    count = COUNTS[len(holders) - 2] if len(holders) - 2 < len(COUNTS) else str(len(holders))
    answers = all(is_answer(telling.event(key)) for key in holders)
    return f"{title}.{before} {count} " + ("answers set it and never met." if answers else "changes never met.")


def follow_up(telling: Telling, choice: Choice, notes: Notes) -> list[str]:
    """A further change of an answer that may no longer count: it stays or goes back."""
    (_, stays), (_, back) = choice.options
    labels = " and ".join(f'"{label}"' for label in dict.fromkeys(telling.label(key) for key in stays.events))
    one = len(stays.events) == 1
    subject = "It" if one else "They"
    field = telling.the(choice.target, choice.path)
    if is_missing(stays.value):
        did = f"{subject} had removed {field}; before it was {entry_words(back.value)}."
    elif is_missing(back.value):
        did = f"{subject} had added {field}: {entry_words(stays.value)}."
    else:
        did = f"{subject} had set {field} to {entry_words(stays.value)}; before it was {entry_words(back.value)}."
    return [
        f"{labels} no longer {'counts' if one else 'count'}. {did}",
        *laid_out(
            (
                Row("Keep it removed" if is_missing(stays.value) else f"Keep {entry_words(stays.value)}", notes.of(choice.id, "a")),
                Row("Take it out again" if is_missing(back.value) else f"Back to {entry_words(back.value)}", notes.of(choice.id, "b")),
            )
        ),
    ]


def condition(choice: Choice) -> str:
    taken: dict[str, list[str]] = {}
    for number, option in choice.when:
        taken.setdefault(number, []).append(option)
    return ", or ".join(f"{number} is {' or '.join(options)}" for number, options in taken.items())


def noted(rows: Sequence[Row], choice: Choice, notes: Notes) -> list[Row]:
    return [replace(row, details=(*row.details, *notes.of(choice.id, name))) for row, (name, _) in zip(rows, choice.options, strict=True)]


def question_lines(telling: Telling, clash: Clash, choice: Choice, total: int, notes: Notes) -> list[str]:
    number = f"{choice.id} of {total}"
    if choice.when:
        return [f"{number}, asked only if {condition(choice)}.", *follow_up(telling, choice, notes)]
    withheld = [f"Not offered yet: {reason}." for reason in choice.withheld]
    if choice.path == CARD:
        rows = [card_row(telling, clash, choice, name, option) for name, option in choice.options]
        lines = [*rivals(telling, clash, choice), *laid_out(noted(rows, choice, notes))]
        return [f"{number}. {telling.question(choice.target)}", *lines, *withheld, "Which one counts?"]
    rows = [field_row(telling, clash, choice, option) if choice.path else whole_row(telling, option) for _, option in choice.options]
    stake = at_stake(telling, choice)
    footer: list[str] = []
    if stake:
        counts = counting(telling, clash, choice)
        if one_each(telling, choice, counts):
            before = next((name for name, option in choice.options if option.as_before), "")
            every = "both are" if len(choice.options) - bool(before) == 2 else "all are"
            footer = [f"The question whose answer loses is open again{f'; with {before}, {every}' if before else ''}."]
        else:
            rows = [
                replace(row, details=(*row.details, *counting_words(telling, clash, stake, counts[name])))
                for row, (name, _) in zip(rows, choice.options, strict=True)
            ]
    lines = [*rivals(telling, clash, choice), *laid_out(noted(rows, choice, notes))]
    return [f"{number}. {heading(telling, choice)}", *lines, *footer, *withheld]


def standing(telling: Telling, clash: Clash) -> list[str]:
    """Each change made apart that no question covers: it is written as it is."""
    questions = [(choice.target, choice.path) for choice in clash.choices]
    lines = []
    for target in clash.targets:
        keys = heads(clash.ledger, target)
        if len(keys) < 2:
            continue
        histories = [clash.ledger.ancestors[key] for key in keys]
        apart = set().union(*histories) - set.intersection(*(set(item) for item in histories))
        for key in sorted(apart, key=lambda name: (telling.event(name).text("at"), name)):
            event = telling.event(key)
            if not in_chain(event, target) or event.text("operation") == "resolve":
                continue
            before = clash.ledger.version(key, target, "before")
            after = clash.ledger.version(key, target, "after")
            for path in sorted(reduced(changed_values(before, after))):
                covered = any(entry == target and (path[: len(other)] == other or other[: len(path)] == path) for entry, other in questions)
                if not covered:
                    lines.append(f"  {telling.name(key)} {change_words(telling, target, path, at(before, path), at(after, path))}")
    return lines


def change_words(telling: Telling, target: str, path: Path, before: Value, after: Value) -> str:
    if is_missing(before):
        return f"added {telling.the(target, path)}: {value_words(after)}"
    if is_missing(after):
        return f"removed {telling.the(target, path)}"
    return f"changed {telling.the(target, path)}: {value_words(before)} -> {value_words(after)}"


def how_to_write(clash: Clash, directory: str) -> list[str]:
    choices = ["  choices: []"]
    if any(not choice.tied for choice in clash.choices):
        choices = ["  choices:", f'    - {{choice: "1", option: a, said: "{SAID_HOLE}"}}   # one line per question answered']
    return [
        f"Nothing is written yet. To write it: ogy resolve {directory} --file <file>, with this in the file",
        f"  seen: {clash.fingerprint}",
        "  by: owner",
        f"  where: {WHERE_HOLE}",
        *choices,
    ]


def asked(telling: Telling, clash: Clash, directory: str) -> list[str]:
    """Everything there is to choose, and how to write the choices; nothing is written."""
    questions = [choice for choice in clash.choices if not choice.tied]
    blocks = []
    if not questions:
        blocks.append(["Nobody disagrees, so there is nothing to choose."])
    elif questions[0].path == CARD:
        holders = {key for choice in questions if not choice.when for _, option in choice.options for key in option.events}
        noun = "answers" if all(is_answer(telling.event(key)) for key in holders) else "changes"
        blocks.append([f"{len(holders)} {noun} never met. Nothing else moves until this is settled."])
    notes = reopenings(telling.snapshot, clash)
    blocks += [question_lines(telling, clash, choice, len(questions), notes) for choice in questions]
    if notes.always:
        blocks.append(list(notes.always))
    if stands := standing(telling, clash):
        blocks.append(["Both stand:", *stands])
    blocks.append(how_to_write(clash, directory))
    return [line for number, block in enumerate(blocks) for line in ([""] if number else []) + block]
