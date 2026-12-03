"""An option that keeps things as they are names what holds today (`keeps` on the option, the name the settling kind gives): each
item is a decision or a rule by its address, or a source (`code:`, `doc:`, a scheme `ontology.yml` declares), or the one word
`none` alone, which states that nothing does. Written on a decision that has an answer in force, such an option sets exactly the
values that answer sets: a put where it differs is refused, so an option labelled as today never carries an older value.

Only the options a put writes are read; an option written before the rule stays as it is. An as-today option is known by its
`keeps`: one written without it is not recognised here (no label is parsed).

Built here: decision software/ontology/decision/status-quo-names-what-holds.
"""

lazy from collections.abc import Iterable, Mapping

from ogy.model import parse_address
from ogy.settle import decisions, settling_of
lazy from ogy.model import Address
lazy from ogy.settle import Decision
lazy from ogy.snapshot import Snapshot

NONE = "none"  # the one item that states nothing makes today so
HOLDERS = ("decision", "rule")  # the kinds whose entries can make today so, beside a source


def _bad_item(snapshot: Snapshot, item: object) -> bool:
    if not isinstance(item, str):
        return True
    if snapshot.ontology.declared.scheme_of(item) is not None:
        return False
    address = parse_address(item, snapshot.ontology)
    return address is None or address not in snapshot.entries or address.kind not in HOLDERS


def _items(given: object, field: str, option: Address, snapshot: Snapshot) -> list[str]:
    items = given if isinstance(given, list) else [given]
    if NONE in items:
        return [] if items == [NONE] else [f"{option} names `{NONE}` in `{field}` beside other items: `{NONE}` stands alone"]
    return [
        f"{option} `{field}` names {item}: a decision or rule by its address, a source (code:, doc:), or `{NONE}` alone"
        for item in items
        if _bad_item(snapshot, item)
    ]


def _sets(decision: Decision, key: str) -> Mapping[str, object]:
    return decision.options.get(key) or {}


def refused(snapshot: Snapshot, options: Iterable[Address]) -> list[str]:
    """Why a put is refused: each as-today option it writes whose `keeps` names something else, or that sets other values than
    the answer in force."""
    names = settling_of(snapshot)
    if names is None or names.keeps is None:
        return []
    by_address = {decision.address: decision for decision in decisions(snapshot)}
    problems: list[str] = []
    for option in sorted(options):
        given = snapshot.entries[option].fields.get(names.keeps)
        parent = option.parent()
        decision = by_address.get(parent) if parent is not None else None
        if given is None or decision is None:
            continue
        problems += _items(given, names.keeps, option, snapshot)
        force = decision.in_force
        if force and force.by_answer and force.option != option.key and _sets(decision, option.key) != force.sets:
            problems.append(
                f"{option} keeps things as they are (`{names.keeps}`) but sets other values than {force.option}, the answer in "
                "force: set exactly what it sets"
            )
    return problems
