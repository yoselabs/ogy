"""The requirements a `put` holds entries to (`on_put` in a kind file): an entry the batch writes, or one a written entry linked
to before, is refused while it leaves such a requirement unmet that it met before (or did not exist). What the base already
left unmet stays work (`ogy work`), never a refusal: only a new write is refused.

Built here: decision software/ontology/decision/decision-stands-alone, and decision software/ontology/decision/decision-names-its-reasons
(a decision's `requires` in its kind file asks `because`).
"""

lazy from collections.abc import Iterable

from ogy.links import link_items, resolve
from ogy.requires import unmet
lazy from ogy.model import Address
lazy from ogy.snapshot import Snapshot


def neighbours(snapshot: Snapshot, written: Iterable[Address]) -> set[Address]:
    """The entries the written ones link to: a write that cuts a link changes what its target meets."""
    found: set[Address] = set()
    for address in written:
        entry = snapshot.entries.get(address)
        for item in link_items(snapshot.ontology, entry) if entry is not None else ():
            if (target := resolve(snapshot.ontology, snapshot.entries, address, item).target) is not None:
                found.add(target)
    return found


def _unmet(snapshot: Snapshot, address: Address) -> list[str]:
    """The `on_put` requirements the entry does not meet, by their error."""
    return [need.error for work in (True, False) for need in unmet(snapshot, address, work=work) if need.on_put]


def refused(before: Snapshot, after: Snapshot, written: Iterable[Address]) -> list[str]:
    """Why the batch may not be written. A rule is met by a link (`constrains`, or a `satisfies` written in the same call) or
    by its proof."""
    written = set(written)
    found: list[str] = []
    for address in sorted(written | neighbours(before, written)):
        if address not in after.entries:
            continue
        old = set(_unmet(before, address)) if address in before.entries else set()
        proof = " or give its proof" if after.kind_of(address).needs_proof else ""
        owed = [error for error in _unmet(after, address) if error not in old]
        if owed and (broken := _broken(after, address)):
            found += broken  # the link that does not resolve is the cause: name it, not the requirement it leaves unmet
            continue
        found += [f"{address}: {error}; link it in this call{proof} (`ogy kinds {address.kind}`)" for error in owed]
    return found


def _broken(snapshot: Snapshot, address: Address) -> list[str]:
    """The links of the entry that point at nothing, at several entries or at the wrong kind: what a requirement along them is unmet for."""
    entry = snapshot.entries[address]
    found: list[str] = []
    for item in link_items(snapshot.ontology, entry):
        resolved = resolve(snapshot.ontology, snapshot.entries, address, item)
        if resolved.problem is not None:
            found.append(f"{resolved.problem.value}: {address}: {resolved.detail}")
    return found
