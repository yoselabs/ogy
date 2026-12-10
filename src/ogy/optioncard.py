"""The lines a review card prints under one option: what choosing it makes true, one line per field the option kind declares as
carrying meaning beside its label (`ogy.meaning.effects`): an entry it sets, the decisions and areas it lets the agent answer for
the owner (`delegates`), and every other field it gives. On a card asked again, what the proposed option drops from and adds to
the option in force: the words of its label, each value it sets and each other effect it gives.

Built here: decision software/writes/decision/option-effects-declared.
Built here: decision product/review/decision/card-prints-delegates.
Built here: decision product/review/decision/re-ask-card-shows-drops."""

import re
lazy from collections.abc import Mapping

from ogy.meaning import effect
from ogy.model import parse_address
from ogy.removalcost import phrase
lazy from ogy.kinds import Settling
lazy from ogy.model import Address
lazy from ogy.snapshot import Snapshot


def plain(value: object) -> str:
    """A field value as one line: a list joined by commas."""
    return ", ".join(map(str, value)) if isinstance(value, list) else str(value)


def set_lines(snapshot: Snapshot, sets: object, cost: Mapping[str, list[str]]) -> list[str]:
    """One line per entry the option sets: its sentence, its other fields, or that it does not exist and what links to it
    (`ogy.removalcost`)."""
    if not isinstance(sets, dict):
        return []
    lines: list[str] = []
    for target, fields in sets.items():
        if not isinstance(fields, dict):
            lines.append(f"{target} does not exist" + (f"; {phrase(cost[target])}" if target in cost else ""))
            continue
        address = parse_address(str(target), snapshot.ontology)
        kind = snapshot.ontology.get(address.kind) if address else None
        sentence = kind.sentence if kind else None
        says = fields.get(sentence) if sentence else None
        rest = ", ".join(f"{name} = {value}" for name, value in fields.items() if name != sentence)
        lines.append(f"{target}: {says}" if isinstance(says, str) else f"{target}")
        if rest:
            lines[-1] += ("; " if isinstance(says, str) else ": ") + rest
    return lines


def field_line(names: Settling, name: str, value: object) -> str:
    """One effect field other than `sets`, as the card prints it."""
    if name == names.delegates:
        return f"the agent may answer for you: {plain(value)}"
    if name == "declares" and isinstance(value, dict):
        return "adds fields to kinds: " + ", ".join(
            f"{kind}.{field}" for kind, fields in value.items() for field in (fields if isinstance(fields, dict) else [""])
        )
    return f"{name}: {plain(value)}"


def then_lines(snapshot: Snapshot, names: Settling, option: Address, cost: Mapping[str, list[str]]) -> tuple[str, ...]:
    """What choosing the option makes true: every effect field it gives, `sets` as one line per entry."""
    kind, entry = snapshot.ontology.get(option.kind), snapshot.entries.get(option)
    found = effect(kind, entry.fields) if kind and entry else {}
    lines = set_lines(snapshot, found.pop(names.sets, None), cost)
    return (*lines, *(field_line(names, name, value) for name, value in found.items()))


_WORD = re.compile(r"[\w'-]+")


def _words(text: str | None) -> list[str]:
    return list(dict.fromkeys(word.lower() for word in _WORD.findall(text or "")))


def _items(names: Settling, found: Mapping[str, object]) -> dict[tuple[str, str], object]:
    """An option's effect as single facts: (entry, field) -> value it sets, (entry, "") -> None for one that does not exist,
    (field, item) -> True for each item of a list field, (field, "") -> its value otherwise."""
    items: dict[tuple[str, str], object] = {}
    for name, value in found.items():
        if name == names.sets and isinstance(value, Mapping):
            for target, fields in value.items():
                given = fields.items() if isinstance(fields, Mapping) else [("", None)]
                items |= {(str(target), str(field)): item for field, item in given}
        elif isinstance(value, list):
            items |= {(name, str(item)): True for item in value}
        else:
            items[(name, "")] = value
    return items


def _fact(names: Settling, key: tuple[str, str], value: object) -> str:
    first, second = key
    if value is True:
        return field_line(names, first, second)
    if not second:
        return f"{first} does not exist" if value is None else f"{first}: {plain(value)}"
    return f"{first}: {second} = {plain(value)}"


def _side(names: Settling, words: list[str], facts: dict[tuple[str, str], object], other: dict[tuple[str, str], object]) -> str:
    left = [_fact(names, key, value) for key, value in facts.items() if key not in other or other[key] != value]
    return "; ".join([*([f"words: {' '.join(words)}"] if words else []), *left]) or "nothing"


def difference(snapshot: Snapshot, names: Settling, kept: Address, proposed: Address) -> tuple[str, ...]:
    """What the proposed option drops from the option in force and what it adds: label words, set values, other effects."""
    kind = snapshot.ontology.get(kept.kind)
    sides = [(snapshot.entries.get(at), snapshot.sentence(at) if at in snapshot.entries else None) for at in (kept, proposed)]
    (old, old_label), (new, new_label) = sides
    if kind is None or old is None or new is None:
        return ()
    was, now = _items(names, effect(kind, old.fields)), _items(names, effect(kind, new.fields))
    old_words, new_words = _words(old_label), _words(new_label)
    return (
        f"Drops from the answer in force: {_side(names, [w for w in old_words if w not in new_words], was, now)}",
        f"Adds to it: {_side(names, [w for w in new_words if w not in old_words], now, was)}",
    )
