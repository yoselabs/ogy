"""What a context says about the decisions it names: beside each decision a context names by address, the option in force and
its day, printed from the record so the text need not type them.

Built here: decision software/ontology/decision/note-facts-and-record-facts, answered record-or-note.
"""

from ogy.model import Address, parse_address
from ogy.prose import addresses, heads
from ogy.settle import Decision, decisions
lazy from ogy.snapshot import Snapshot


def force_line(decision: Decision) -> str:
    """`<decision>: in force <option>, <day>`; an unanswered one says it is only proposed."""
    force, newest = decision.in_force, decision.newest
    if force is None:
        return f"{decision.address}: no option in force"
    if not force.by_answer or newest is None or newest.at is None:
        return f"{decision.address}: proposed {force.option}, not answered"
    return f"{decision.address}: in force {force.option}, {newest.at.date().isoformat()}"


def named_force(snapshot: Snapshot, address: Address) -> tuple[str, ...]:
    """One line per decision the entry's context names by address (itself left out), in the order named."""
    kind = snapshot.ontology.settling_kind()
    entry = snapshot.entries.get(address)
    if kind is None or kind.settling is None or entry is None:
        return ()
    text = entry.text(kind.settling.context) if kind.settling.context else None
    by_address = {item.address: item for item in decisions(snapshot)}
    found: dict[Address, None] = {}
    for token in addresses(text or "", heads(snapshot), snapshot.ontology):
        target = parse_address(token, snapshot.ontology)
        found |= {target: None} if target in by_address and target != address else {}
    return tuple(force_line(by_address[target]) for target in found)
