"""Prevention is built first, per decision (decisions product/capture/decision/prevention-built-first, option `ranked`, and
software/writes/decision/rule-decision-runs-its-check, option `built-before-asked`): a decision with no answer whose proposal
sets a rule that constrains a decision, a review round or an entry stays out of review rounds until that rule's built line
matches it now (`built.work_left`). A starter review card (a decision in its layer's inbox area) and a decision asked again (it
already has an answer) are never held; every other decision is asked. The review card of a held-to-be decision prints the
rule's proofs and its built line (`card_checks`).

The build of a rule that an answered decision set to hold decisions or review rounds is the do-now line's own class, ahead of
all other work except a finding (`holding`, read by `ogy.donow`).

Built here: rule product/capture/rule/prevention-built-first.
Built here: rule software/writes/rule/rule-decision-runs-its-check.
"""

lazy from collections.abc import Collection, Mapping

from ogy import built
from ogy.settle import Decision, decisions
lazy from ogy.built import Line
lazy from ogy.model import Address, parse_address
lazy from ogy.snapshot import Snapshot
lazy from ogy.status import Card

HOLDS = frozenset({"product/review/entity/decision", "product/review/entity/review-round", "product/capture/entity/entry"})
RULE = "rule"


def _constrains(snapshot: Snapshot, text: str, given: object) -> bool:
    """The rule at `text` constrains an entity of `HOLDS`: from its entry, else from the fields an option gives it."""
    address = snapshot.resolve(text)
    fields = snapshot.entries[address].fields if address is not None and address in snapshot.entries else given
    links = fields.get("constrains") if isinstance(fields, Mapping) else None
    return isinstance(links, list) and any(str(snapshot.resolve(str(link)) or link) in HOLDS for link in links)


def _unbuilt(snapshot: Snapshot, record: Mapping[str, Line], text: str) -> Address | None:
    """The rule at `text` when its built line does not match it now (or it is not written yet, so has none)."""
    address = snapshot.resolve(text) or parse_address(text, snapshot.ontology)
    if address is None or address.kind != RULE:
        return None
    if address not in snapshot.entries:
        return address
    return address if built.work_left(record, {str(address): snapshot.parts(address)}) else None


def holders(snapshot: Snapshot) -> list[Address]:
    """The rules an answer in force set that constrain a decision, a review round or an entry, in address order (built or not)."""
    found: set[Address] = set()
    for decision in decisions(snapshot):
        force = decision.in_force
        if force is None or not force.by_answer:
            continue
        for text, given in force.sets.items():
            at = snapshot.resolve(text)
            if given is not None and at is not None and at.kind == RULE and _constrains(snapshot, text, given):
                found.add(at)
    return sorted(found, key=str)


def holding(snapshot: Snapshot, unbuilt: Collection[str]) -> list[Address]:
    """The `holders` among the work left (`unbuilt`: the addresses of the work left): `ogy.donow` ranks their build first."""
    return [rule for rule in holders(snapshot) if str(rule) in unbuilt]


def checks(snapshot: Snapshot, record: Mapping[str, Line], decision: Decision) -> list[Address]:
    """The unbuilt rules the proposal of a decision with no answer sets that constrain a decision, a review round or an entry."""
    force = decision.in_force
    if decision.answers or force is None or force.by_answer:
        return []
    found = (
        _unbuilt(snapshot, record, text) for text, given in force.sets.items() if given is not None and _constrains(snapshot, text, given)
    )
    return sorted({rule for rule in found if rule is not None}, key=str)


def held(snapshot: Snapshot, record: Mapping[str, Line]) -> dict[Address, list[Address]]:
    """Each decision held out of review rounds, with the unbuilt rules that hold it; the inbox's starter cards and decisions
    asked again are never held."""
    inbox = snapshot.ontology.declared.inbox
    pairs = ((item.address, checks(snapshot, record, item)) for item in decisions(snapshot) if item.address.area != inbox)
    return {address: rules for address, rules in pairs if rules}


def line(found: Mapping[Address, list[Address]]) -> list[str]:
    """The line a review ends with while decisions are held, naming each with its rule; nothing when none is."""
    if not found:
        return []
    named = "; ".join(f"{address} ({', '.join(map(str, rules))})" for address, rules in found.items())
    return [f"held out of review: {len(found)} decision(s) until their check rule is built (ogy work): {named}"]


def card_checks(snapshot: Snapshot, record: Mapping[str, Line], card: Card) -> tuple[str, ...]:
    """The lines a question card prints for the check rules its decision's proposal sets: each rule's proofs and built line."""
    found = next((item for item in decisions(snapshot) if item.address == card.address), None)
    force = found.in_force if found else None
    if card.kind != "question" or found is None or found.answers or force is None or force.by_answer:
        return ()
    lines: list[str] = []
    for text, given in force.sets.items():
        if given is None or not _constrains(snapshot, text, given):
            continue
        address = snapshot.resolve(text)
        entry = snapshot.entries.get(address) if address is not None else None
        proofs = entry.fields.get(snapshot.ontology.declared.roles.proof) if entry else None
        state = "no entry yet" if address is None or entry is None else _state(snapshot, record, address)
        shown = ", ".join(map(str, proofs)) if isinstance(proofs, list) and proofs else "none named"
        lines.append(f"check rule {text}: proofs: {shown}; built line: {state}")
    return tuple(lines)


def _state(snapshot: Snapshot, record: Mapping[str, Line], address: Address) -> str:
    left = built.work_left(record, {str(address): snapshot.parts(address)})
    return "matches it now" if not left else f"{next(iter(left.values()))}: does not match it now"
