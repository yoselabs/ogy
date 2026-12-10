"""An option that adds a field to a kind declares it in `declares` (decision software/writes/decision/new-field-declared-and-linted,
option `declared-on-option`): `{kind: {field: <the field as the kind file's `fields` writes it>}}`. The put's trial adds each
declared field to its kind in memory and runs the kind lint (`ogy.kindlint.problems`); a put whose declared field brings a
problem the kinds did not have is refused. A field named only in prose is no declaration: it is linted at build.

Built here: rule software/writes/rule/new-field-declared-and-linted.
"""

lazy from collections.abc import Iterable, Mapping

from pydantic import ValidationError

from ogy.kindlint import problems
from ogy.kinds import FieldSpec
lazy from ogy.kinds import Kind
lazy from ogy.model import Address
lazy from ogy.snapshot import Snapshot

DECLARES = "declares"


def shape_problems(value: object) -> list[str]:
    """`{kind: {field: {spec}}}`: each spec is a field as a kind file writes it; what it names is linted by `refused`."""
    if not isinstance(value, dict) or not value:
        return ["is a mapping of kind to {field: the field as the kind file writes it}"]
    found: list[str] = []
    for name, fields in value.items():
        if not isinstance(fields, dict) or not fields:
            found.append(f"{name} is a mapping of field name to the field as the kind file writes it")
            continue
        for field, spec in fields.items():
            try:
                FieldSpec(**(spec if isinstance(spec, dict) else {}))
            except (ValidationError, TypeError) as error:
                found.append(f"{name}.{field} is no field of a kind file: {str(error).splitlines()[0]}")
    return found


def _declared(snapshot: Snapshot, written: Iterable[Address]) -> dict[str, dict[str, object]]:
    """What the written options declare, kind -> field -> spec."""
    found: dict[str, dict[str, object]] = {}
    roots = [str(address) for address in written]
    for address in sorted(at for at in snapshot.entries if any(str(at) == root or str(at).startswith(f"{root}/") for root in roots)):
        value = snapshot.entries[address].fields.get(DECLARES)
        if isinstance(value, dict):
            for name, fields in value.items():
                if isinstance(fields, dict):
                    found.setdefault(str(name), {}).update(fields)
    return found


def _with(kinds: Mapping[str, Kind], declared: Mapping[str, dict[str, object]]) -> tuple[dict[str, Kind], list[str]]:
    """The kinds with each declared field added in memory, and what keeps one from being added."""
    made: dict[str, Kind] = dict(kinds)
    found: list[str] = []
    for name, fields in sorted(declared.items()):
        if name not in made:
            found.append(f"declares: {name} is no kind of this ontology")
            continue
        try:
            added = {field: FieldSpec(**dict(spec)) for field, spec in fields.items() if isinstance(spec, dict)}
            made[name] = made[name].model_copy(update={"fields": {**made[name].fields, **added}})
        except (ValidationError, TypeError) as error:
            found.append(f"declares: {name}: {str(error).splitlines()[0]}")
    return made, found


def refused(after: Snapshot, written: Iterable[Address]) -> list[str]:
    """Why the put is refused: a declared field that brings a kind lint problem the kinds did not have."""
    declared = _declared(after, written)
    if not declared:
        return []
    ontology = after.ontology
    made, found = _with(ontology.kinds, declared)
    known = set(problems(ontology.kinds, ontology.declared))
    return [
        *found,
        *(f"declares: the field brings a kind problem: {item}" for item in problems(made, ontology.declared) if item not in known),
    ]
