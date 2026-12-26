"""One resolve verb: without a file it shows the open choices of every clash and writes nothing; with one it settles them all."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Annotated
lazy from pathlib import Path

import any_yaml
import verbs
from pydantic import Field
from verb_cli import POSITIONAL

from ogy.adapters.command_output import Out, read_batch
from ogy.adapters.refusals import UsageRefusedError
from ogy.adapters.verb_run import contain_batch, execute, locate
from ogy.effective.assignments import effective_answers
from ogy.entries.fields import changed_values
from ogy.entries.model import record_data
from ogy.entries.values import Unresolved, is_missing
from ogy.events.history_plan import WAY_OUT
from ogy.events.history_resolve import heads, shown_value
from ogy.events.history_writes import CARD, at, chosen_option, in_chain, is_answer, reduced
from ogy.events.speaker import display_name
from ogy.write.resolve import open_clash, resolve_clash
lazy from ogy.entries.model import Value
lazy from ogy.events.history_plan import Choice, Option
lazy from ogy.events.history_resolve import Clash
lazy from ogy.storage.snapshot import Snapshot
lazy from ogy.storage.storage import StorageBaseline

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.entries.model import Record

__all__ = ["NAME", "Resolve"]

NAME = "resolve"


def text(value: Value) -> str:
    return "nothing" if is_missing(value) else json.dumps(value, ensure_ascii=False, sort_keys=True)


def asks(snapshot: Snapshot, choice: Choice) -> str:
    if choice.path == CARD:
        entry = snapshot.entries.get(choice.target)
        return f"{choice.target}: {entry.text('says') if entry is not None else 'which answer counts?'}"
    return f"{choice.target} {'.'.join(choice.path)}" if choice.path else f"{choice.target}: keep the entry or remove it?"


def whole_label(snapshot: Snapshot, option: Option) -> str:
    """One way to have or not have an entry: "keep it as Bob changed it", "remove it as Alice did", "as before"."""
    gone = is_missing(option.value)
    if option.as_before:
        return "as before: no such entry" if gone else "as before"
    names = " and ".join(dict.fromkeys(display_name(snapshot.history.events[key]) for key in option.events))
    return f"remove the entry as {names} did" if gone else f"keep the entry as {names} changed it"


def label(snapshot: Snapshot, choice: Choice, option: Option) -> str:
    if not choice.path:
        return whole_label(snapshot, option)
    if option.as_before:
        if choice.when:
            return f"goes back to {text(option.value)}"
        return "as before: " + ("no answer, the question is open" if choice.path == CARD else text(option.value))
    if option.stays:
        return f"stays {text(option.value)}"
    return text(option.value) if choice.path != CARD else answer_label(snapshot, option)


def answer_label(snapshot: Snapshot, option: Option) -> str:
    event = snapshot.history.events[option.events[0]]
    if not event.child("choice").text("option"):
        return postponed(event)
    chosen = snapshot.history.reviewed_option(event, snapshot.entries)
    return chosen.text("says") or chosen.text("label") or event.child("choice").text("option")


def postponed(event: Record) -> str:
    """A postponement that named no leaning."""
    return f"postponed until {event.value('until')}, no option named"


def answer_words(snapshot: Snapshot, key: str) -> str:
    event = snapshot.history.events[key]
    chosen = event.child("choice").text("option")
    words = f"the answer {chosen}" if chosen else f"the answer ({postponed(event)})"
    return f"{words} to {event.child('choice').text('decision')} ({event.text('said')})"


def who(snapshot: Snapshot, key: str) -> str:
    event = snapshot.history.events[key]
    said = f': "{event.text("said")}"' if event.has("said") else ""
    return f"{display_name(event)} in {event.text('where')}, {event.text('at')[:10]}, {event.text('operation')}{said}"


def effects(clash: Clash, choice: Choice, name: str, option: Option) -> list[str]:
    """What picking this answer does to the fields that follow it, and what else it takes to count."""
    lines = [
        f"sets {field.target} {'.'.join(field.path)} to {text(option_of.value)}"
        for field in clash.choices
        for card, picked, own in field.tied
        if (card, picked) == (choice.id, name) and (option_of := field.option(own)) is not None
    ]
    if choice.path != CARD:
        return lines
    for field in clash.choices:
        if field.tied or field.path == CARD:
            continue
        for key in option.events:
            held = clash.ledger.held(key, field.target)
            lines += [
                f"counts only if choice {field.id} keeps {text(value)}"
                for path, value in sorted(held.items())
                if path[: len(field.path)] == field.path
            ]
    return lines


def option_view(snapshot: Snapshot, clash: Clash, choice: Choice, name: str, option: Option) -> dict[str, Value]:
    dropped = [key for key in option.set_aside if is_answer(snapshot.history.events[key]) and key not in snapshot.history.set_aside]
    view: dict[str, Value] = {
        "id": name,
        "label": label(snapshot, choice, option),
        "value": shown_value(option.value),
        "who": [who(snapshot, key) for key in option.events],
    }
    follows = effects(clash, choice, name, option)
    follows += [f"sets aside {answer_words(snapshot, key)}; that question opens again" for key in dropped]
    if follows:
        view["follows"] = list(follows)
    return view


def stands(clash: Clash, snapshot: Snapshot) -> list[str]:
    """Each change made apart that no question covers: it is written as it is."""
    asked = [(choice.target, choice.path) for choice in clash.choices]
    lines = []
    for target in clash.targets:
        keys = heads(clash.ledger, target)
        if len(keys) < 2:
            continue
        histories = [clash.ledger.ancestors[key] for key in keys]
        apart = set().union(*histories) - set.intersection(*(set(item) for item in histories))
        for key in sorted(apart, key=lambda name: (snapshot.history.events[name].text("at"), name)):
            event = snapshot.history.events[key]
            if not in_chain(event, target) or event.text("operation") == "resolve":
                continue
            before = clash.ledger.version(key, target, "before")
            after = clash.ledger.version(key, target, "after")
            for path in sorted(reduced(changed_values(before, after))):
                covered = any(entry == target and (path[: len(other)] == other or other[: len(path)] == path) for entry, other in asked)
                if not covered:
                    lines.append(f"{target} {'.'.join(path)}: {text(at(before, path))} -> {text(at(after, path))} ({who(snapshot, key)})")
    return lines


def view(snapshot: Snapshot, clash: Clash) -> dict[str, Value]:
    choices: list[Value] = []
    for choice in clash.choices:
        if choice.tied:
            continue
        item: dict[str, Value] = {
            "id": choice.id,
            "asks": asks(snapshot, choice),
            "options": [option_view(snapshot, clash, choice, name, option) for name, option in choice.options],
        }
        if choice.when:
            item["when"] = [{name: option} for name, option in choice.when]
        if choice.withheld:
            item["not_yet"] = [*choice.withheld, f"{WAY_OUT}."]
        choices.append(item)
    return {"fingerprint": clash.fingerprint, "stands": list(stands(clash, snapshot)), "choices": choices}


def show(out: Out, snapshot: Snapshot) -> int:
    try:
        clash = open_clash(snapshot)
    except ValueError as error:
        out.write(f"{error}\n")
        return 3
    if not clash.targets:
        out.write("nothing to resolve\n")
        return 0
    out.write(any_yaml.dump(view(snapshot, clash)))
    if not clash.choices:
        out.write("Nobody disagrees: resolve --file with `choices: []` writes the sum and records nothing.\n")
    return 1


def settled_lines(before: Snapshot, after: Snapshot, results: Mapping[str, Value]) -> list[str]:
    """What this resolve did: each choice, each answer it unseated, each field of a file it changed and the cards left open."""
    history = after.history
    fresh = [event for key, event in history.events.items() if key not in before.history.events]
    choices = [choice for event in fresh for choice in event.child("resolve").records("choices")]
    by = "".join(f" by {display_name(event)}" for event in fresh)
    lines = [f"settled, {len(choices)} choices{by}" if fresh else "written; nothing was chosen, so nothing is recorded"]
    for choice in choices:
        field = choice.strings("field")
        name = "the answer" if tuple(field) == CARD else ".".join(field) or "(the whole entry)"
        option = chosen_option(choice)
        lines.append(
            f"choice {choice.text('choice')}: {choice.text('target')} {name}: {text(option.data.get('value', Unresolved.MISSING))}"
        )
    unseated = sorted(history.set_aside - before.history.set_aside)
    answers = [key for key in unseated if is_answer(history.events[key])]
    lines += [f"set aside: {answer_words(after, key)}" for key in answers]
    for target, value in sorted(results.items()):
        old = record_data(before.entries[target]) if target in before.entries else Unresolved.MISSING
        lines += [
            f"changed in the file: {target} {'.'.join(path)}: from {text(at(old, path))} to {text(new)}"
            for path, new in sorted(reduced(changed_values(old, value)).items())
        ]
    cards = {history.events[key].child("choice").text("decision") for key in answers}
    cards |= {choice.text("target") for choice in choices if tuple(choice.strings("field")) == CARD}
    if reopened := sorted(cards - {answer.decision for answer in effective_answers(after)}):
        lines.append(f"open again: {', '.join(reopened)}")
    return [*lines, "next: git add the entries and git commit"]


def settle(out: Out, snapshot: Snapshot, directory: Path, file: Path, name: str | None) -> int:
    try:
        request = read_batch(snapshot, file)
    except (OSError, UnicodeError, ValueError, any_yaml.YAMLError) as error:
        out.write(f"invalid choices file: {error}\n")
        return 3
    result, results = resolve_clash(directory, request, name=name, repository=snapshot.repository)
    if not result.can_save:
        # Every refusal here is the person's to settle: the text says how, so no policy line for an agent follows it.
        for finding in result.findings:
            out.write(f"{finding.text}\n")
        return 3
    if result.snapshot is not None:
        for line in settled_lines(snapshot, result.snapshot, results):
            out.write(f"{line}\n")
    return 0


class Resolve:
    @verbs.write(destructive=True, idempotent=False, open_world=False)
    def resolve(
        self,
        directory: Annotated[Path, POSITIONAL, Field(description="the directory of entries to resolve in")],
        *,
        file: Annotated[
            Path | None,
            Field(description="YAML or JSON choices file: seen, by: owner, where, choices [{choice, option, said}]; without it, only read"),
        ] = None,
        name: Annotated[str | None, Field(description="name of the person who chose; default git user.name")] = None,
    ) -> verbs.Outcome:
        """Show every open choice of the base's clashes and their fingerprint; with a file of the owner's choices, settle them all."""
        shared = verbs.shared()
        if (shared.rev or ".") != ".":
            message = "only the working copy can be resolved"
            raise UsageRefusedError(message)
        where_to = locate(shared, directory)
        batch = contain_batch(shared, directory, file)

        def run(out: Out, snapshot: Snapshot, baseline: StorageBaseline | None) -> int:
            del baseline
            return show(out, snapshot) if batch is None else settle(out, snapshot, where_to, batch, name)

        return execute(shared, where_to, run)
