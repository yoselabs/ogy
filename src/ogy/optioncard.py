"""The lines a review card prints under one option: what choosing it makes true, one line per field the option kind declares as
carrying meaning beside its label (`ogy.meaning.effects`): an entry it sets, the decisions and areas it lets the agent answer for
the owner (`delegates`), and every other field it gives.

Built here: decision software/writes/decision/option-effects-declared.
Built here: decision product/review/decision/card-prints-delegates."""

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
    return f"{name}: {plain(value)}"


def then_lines(snapshot: Snapshot, names: Settling, option: Address, cost: Mapping[str, list[str]]) -> tuple[str, ...]:
    """What choosing the option makes true: every effect field it gives, `sets` as one line per entry."""
    kind, entry = snapshot.ontology.get(option.kind), snapshot.entries.get(option)
    found = effect(kind, entry.fields) if kind and entry else {}
    lines = set_lines(snapshot, found.pop(names.sets, None), cost)
    return (*lines, *(field_line(names, name, value) for name, value in found.items()))
