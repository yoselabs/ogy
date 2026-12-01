"""The inbox area of each layer (`inbox` in ontology.yml) holds a starter card while it waits for its answer. Once answered,
the card and every entry its answer wrote are moved to the area they belong in: one left there is `inbox-left` work. A move
of a card out of the inbox carries the addresses its options set to null under the inbox (entries that never existed), so
the card names nothing in the inbox afterwards.

Built here: decision software/checks/decision/inbox-empties.
"""

from ogy.model import Address, parse_address
from ogy.settle import answered, decisions
from ogy.writes import WriteRefusedError
lazy from ogy.snapshot import Snapshot

LEFT = "inbox-left"
NOTE = "answered and still in the inbox: ogy move it (the card and what its answer set) to the area it belongs in"


def left(snapshot: Snapshot) -> list[tuple[str, str, str]]:
    """(address, status, note) of each answered decision, and each entry an answer wrote, that is still in an inbox area."""
    inbox = snapshot.ontology.declared.inbox
    if inbox is None:
        return []
    found = decisions(snapshot)
    cards, written = answered(found)
    entries = {address for text in written if (address := snapshot.resolve(text)) is not None and address.parent() is None}
    return [(str(address), LEFT, NOTE) for address in sorted(cards | entries) if address.area == inbox]


def carried(snapshot: Snapshot, old: Address, new: Address) -> dict[Address, Address]:
    """For a decision moved out of the inbox: each address under its old home that one of its options or its proposal sets to
    null and that does not exist -> the same address under the new home; refused when that one exists."""
    inbox = snapshot.ontology.declared.inbox
    decision = next((item for item in decisions(snapshot) if item.address == old), None)
    if decision is None or old.area != inbox or new.home == old.home:
        return {}
    names = decision.names
    proposal = decision.proposal.fields.get(names.sets) if decision.proposal is not None else None
    given = [*decision.options.values(), *([proposal] if isinstance(proposal, dict) else [])]
    nulls = {str(text) for sets in given for text, value in sets.items() if value is None}
    table: dict[Address, Address] = {}
    for text in sorted(nulls):
        address = parse_address(text, snapshot.ontology)
        if address is None or address.home != old.home or address in snapshot.entries:
            continue
        moved = Address(new.layer, new.area, address.path)
        if moved in snapshot.entries:
            raise WriteRefusedError([f"{text} would become {moved}, which exists: move or rename that entry first"])
        table[address] = moved
    return table
