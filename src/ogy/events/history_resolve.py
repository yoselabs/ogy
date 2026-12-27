"""The owner's choices end a clash: one sealed event records each question, what was shown and what was chosen, and the entries
are written as the sum of every change in force, whichever side Git kept."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

from ogy.entries.fields import prescribed_fields
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Record, literal_data, record_data, same_literal
from ogy.entries.values import Value, is_missing
from ogy.events.history_events import require
from ogy.events.history_merge import aside_within, competing, fold, touching, with_history
from ogy.events.history_moves import follow_mapping, move_aliases
from ogy.events.history_plan import active, open_choices
from ogy.events.history_writes import Ledger, in_chain

if TYPE_CHECKING:
    from collections.abc import Collection, Mapping

    from ogy.events.history_plan import Choice, Option

PROVISIONAL = "provisional"


@dataclass(frozen=True)
class Clash:
    """What is open, as read: the questions, and the fingerprint the choices must name."""

    ledger: Ledger
    targets: tuple[str, ...]  # the entries that are not settled or not written
    choices: tuple[Choice, ...]
    fingerprint: str


@dataclass(frozen=True)
class Pick:
    option: str
    said: str


@dataclass(frozen=True)
class Settlement:
    data: dict[str, Value] | None  # the resolve event; none when nothing was chosen
    results: dict[str, Value]  # each settled entry's content


def heads(ledger: Ledger, target: str) -> list[str]:
    """The events of `target` that no other of them follows."""
    found = touching(ledger, target)
    return sorted(key for key in found if not any(key != other and key in ledger.ancestors[other] for other in found))


def unrecorded(entry: Record, versions: list[Value]) -> list[str]:
    """The fields of a live entry that no recorded version holds: writing over the file would lose them."""
    known = [dict(prescribed_fields(version)) for version in versions]
    return sorted(
        ".".join(path)
        for path, value in prescribed_fields(record_data(entry))
        if path and not any(path in version and same_literal(version[path], value) for version in known)
    )


def require_recorded(ledger: Ledger, entries: Mapping[str, Record], target: str) -> None:
    live = entries.get(target)
    if live is None:
        return
    versions = [
        ledger.version(key, target, side)
        for key in sorted(touching(ledger, target))
        for side in ("before", "after")
        if isinstance(ledger.events[key].child(side).value(target), str)
    ]
    # An entry written apart from a rename still cites the old id; the history reads it as the new one.
    lost = unrecorded(Record(follow_mapping(record_data(live), move_aliases(ledger.events)), readonly=True), versions)
    require(
        not lost,
        f"cannot resolve {target}: the entry file matches no version either line recorded ({', '.join(lost)});"
        " put one side's file back; nothing was changed",
    )


def shown(option: Option) -> dict[str, Value]:
    record: dict[str, Value] = {"events": list(option.events)}
    if not is_missing(option.value):
        record["value"] = option.value
    return record


def read_clash(ledger: Ledger, entries: Mapping[str, Record], forked: Collection[str]) -> Clash:
    """The questions about the forked entries. Pure but for the last look at the files a settlement would write over."""
    aside = aside_within(ledger, ledger.events.keys())
    choices = open_choices(ledger, forked, aside)
    targets = tuple(sorted({*forked, *(choice.target for choice in choices)}))
    for target in targets:
        require_recorded(ledger, entries, target)
    seen = fingerprint(
        cast(
            "Value",
            [
                "resolve",
                {target: heads(ledger, target) for target in targets},
                {target: record_data(entries[target]) for target in targets if target in entries},
                [
                    [
                        choice.id,
                        choice.target,
                        list(choice.path),
                        [[name, shown(option)] for name, option in choice.options],
                        list(choice.when),
                    ]
                    for choice in choices
                ],
            ],
        )
    )
    return Clash(ledger, targets, tuple(choices), seen)


def chosen_questions(clash: Clash, picks: Mapping[str, Pick]) -> list[Choice]:
    open_ones = [choice for choice in clash.choices if not choice.tied]
    # A wrong letter first: with it, a follow-up that the right one raises would read as "not asked".
    for choice in open_ones:
        if choice.id in picks:
            name, letters = picks[choice.id].option, ", ".join(key for key, _ in choice.options)
            require(choice.option(name) is not None, f"choice {choice.id} has no option {name}: {letters}; nothing was changed")
    asked = active(open_ones, {name: pick.option for name, pick in picks.items()})
    ids = {choice.id for choice in asked}
    missing, extra = sorted(ids - picks.keys()), sorted(picks.keys() - ids)
    require(not missing, f"choice {', '.join(missing)} is missing: every open question is settled at once; nothing was changed")
    require(
        not extra,
        f"choice {', '.join(extra)} is not asked: it does not exist, or the other options chosen do not raise it; nothing was changed",
    )
    return asked


def following_picks(clash: Clash, picks: Mapping[str, Pick]) -> dict[str, Pick]:
    """The picks with those of the fields that follow an answer, each in the words said for that answer."""
    result = dict(picks)
    for choice in clash.choices:
        for card, name, own in choice.tied:
            if picks[card].option == name:
                result[choice.id] = Pick(own, picks[card].said)
    return result


def record_of(choice: Choice, pick: Pick) -> dict[str, Value]:
    option = choice.option(pick.option)
    assert option is not None  # noqa: S101 - checked with the picks
    return {
        "choice": choice.id,
        "target": choice.target,
        "field": list(choice.path),
        "shown": [{"id": name, **shown(item)} for name, item in choice.options],
        "chosen": pick.option,
        "set_aside": list(option.set_aside),
        "said": pick.said,
    }


def event_data(
    clash: Clash, entries: Mapping[str, Record], records: list[Value], targets: list[str], *, where: str, said: str
) -> tuple[dict[str, Value], dict[str, Value]]:
    """The resolve event and the content it leaves: the sum of everything it follows and its own choices."""
    ledger = clash.ledger
    follows: list[Value] = []
    ancestors: set[str] = {PROVISIONAL}
    based = set()
    for target in targets:
        keys = heads(ledger, target)
        follows += [{"event": key, "target": target} for key in keys]
        ancestors |= with_history(ledger, keys)
        if any(in_chain(ledger.events[key], target) for key in touching(ledger, target)):
            based.add(target)
    refs: dict[str, Value] = {target: fingerprint(record_data(entries[target])) for target in targets if target in entries}
    provisional: dict[str, Value] = {
        "operation": "resolve",
        "where": where,
        "by": "owner",
        "before": {target: refs.get(target) for target in targets},
        "after": {target: refs.get(target) for target in targets},
        "base": dict.fromkeys(sorted(based)),
        "follows": follows,
        "resolve": {"seen": clash.fingerprint, "choices": records},
        "said": said,
    }
    after = Ledger(
        {**ledger.events, PROVISIONAL: Record(provisional, readonly=True)},
        {**ledger.ancestors, PROVISIONAL: frozenset(ancestors)},
        ledger.images,
        ledger.held,
    )
    results: dict[str, Value] = {}
    bases: dict[str, Value] = {}
    for target in targets:
        keys = after.ancestors[PROVISIONAL] & touching(after, target)
        require(not competing(after, target, keys), f"cannot resolve {target}: these choices leave it in clash; nothing was changed")
        if target in based:
            merged = fold(after, target, keys)
            require(merged is not None, f"cannot resolve {target}: its lines do not add up to one entry")
            assert merged is not None  # noqa: S101 - required above
            results[target], bases[target] = merged.image, merged.base
        else:
            require(target in entries, f"cannot resolve {target}: it is not in the base")
            results[target] = record_data(entries[target])
    refs = {target: None if is_missing(value) else fingerprint(literal_data(value)) for target, value in results.items()}
    return {**provisional, "before": refs, "after": dict(refs), "base": bases}, results


def settle(clash: Clash, entries: Mapping[str, Record], picks: Mapping[str, Pick], *, where: str) -> Settlement:
    """The event and files for a complete set of picks, or the reason they cannot be taken; nothing is written here."""
    asked = chosen_questions(clash, picks)
    if asked:
        every = following_picks(clash, picks)
        tied = [choice for choice in clash.choices if choice.tied]
        records: list[Value] = [record_of(choice, every[choice.id]) for choice in [*asked, *tied]]
        said = "; ".join(picks[choice.id].said for choice in asked)
        data, results = event_data(clash, entries, records, list(clash.targets), where=where, said=said)
        return Settlement(data, results)
    # Nobody disagrees: only the files lag behind the sum of the changes.
    results = {}
    for target in clash.targets:
        merged = fold(clash.ledger, target, touching(clash.ledger, target))
        require(merged is not None, f"cannot resolve {target}: its lines do not add up to one entry")
        assert merged is not None  # noqa: S101 - required above
        results[target] = merged.image
    return Settlement(None, results)
