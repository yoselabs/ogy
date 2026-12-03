"""Two options of one decision that do the same: equal in every field the option kind declares as an effect (`ogy.meaning`:
what it sets and what it delegates). A put that writes such an option is refused; a pair already standing is work on its decision
(`same effect`), never a finding, since only asking the owner again changes an answered option. A pair is allowed when it
sets only nulls (a no and a not now both remove), and when one of them is the answer in force: a re-ask that only rewords it
repeats it on purpose. An option with no effect is not compared.

Built here: decision software/writes/decision/options-set-different-values.
"""

lazy from collections.abc import Iterable

from ogy.meaning import effect
from ogy.settle import Decision, decisions, settling_of
lazy from ogy.model import Address
lazy from ogy.snapshot import Snapshot

SAME_EFFECT = "same effect"


def _plain(value: object) -> object:
    """A value compared as meaning: a list of links in any order is one set."""
    if isinstance(value, list):
        return sorted(map(str, value))
    return {str(key): _plain(item) for key, item in value.items()} if isinstance(value, dict) else value


def _effect(snapshot: Snapshot, decision: Decision, key: str) -> dict[str, object]:
    kind = snapshot.ontology.get(decision.names.option)
    entry = snapshot.entries.get(decision.address.part(decision.names.option, key))
    return {name: _plain(value) for name, value in effect(kind, entry.fields).items()} if kind and entry else {}


def _nulls_only(decision: Decision, found: dict[str, object]) -> bool:
    """Every value it sets is null, and it does nothing else."""
    sets = found.get(decision.names.sets)
    return set(found) == {decision.names.sets} and isinstance(sets, dict) and all(value is None for value in sets.values())


def twins(snapshot: Snapshot, decision: Decision, key: str) -> list[str]:
    """The other options of the decision that do what `key` does, when the pair is not allowed."""
    force = decision.in_force
    in_force = force.option if force and force.by_answer else None
    mine = _effect(snapshot, decision, key)
    if not mine or _nulls_only(decision, mine) or key == in_force:
        return []
    return [other for other in sorted(decision.options) if other not in (key, in_force) and _effect(snapshot, decision, other) == mine]


def refused(snapshot: Snapshot, options: Iterable[Address]) -> list[str]:
    """Why a put is refused: each option it writes that does what another option of its decision does."""
    names = settling_of(snapshot)
    if names is None:
        return []
    by_address = {decision.address: decision for decision in decisions(snapshot)}
    problems: list[str] = []
    for option in sorted(options):
        parent = option.parent()
        decision = by_address.get(parent) if parent is not None else None
        if decision is not None and (same := twins(snapshot, decision, option.key)):
            problems.append(
                f"{option} sets and delegates what {', '.join(same)} does: two options of one decision differ in what they set or "
                "delegate (merge them, or make one say no with nulls)"
            )
    return problems


def standing(snapshot: Snapshot) -> list[tuple[str, str, str]]:
    """(decision, status, note) for each pair of options already written that do the same: work, never a finding."""
    found: list[tuple[str, str, str]] = []
    for decision in decisions(snapshot):
        pairs = sorted({tuple(sorted((key, other))) for key in decision.options for other in twins(snapshot, decision, key)})
        found += [
            (str(decision.address), SAME_EFFECT, f"options {one} and {two} set and delegate the same: ask again with one of them")
            for one, two in pairs
        ]
    return found
