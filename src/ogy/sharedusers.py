"""A shared area holds only what two areas of its layer use; an entry there that the entries of one area alone link to (it or a
part of it) belongs in that area: `shared-by-one`, fixed with `ogy move`. The layout check (`layout._misplaced`) holds only
the kind; this one holds the use. An entry nothing links to (a glossary term: words, not links) is not counted here.

Built here: decision software/checks/decision/shared-used-by-one.
"""

from ogy.kinds import Shape
from ogy.links import link_items, resolve
from ogy.model import Address, Finding, Problem
lazy from ogy.snapshot import Snapshot
lazy from ogy.source import Source


def _top(address: Address) -> Address:
    while (parent := address.parent()) is not None:
        address = parent
    return address


def users(snapshot: Snapshot) -> dict[Address, set[str]]:
    """Each top-level entry of a shared area -> the areas of its layer (`<layer>/<area>`) whose entries link to it or a part."""
    shared = snapshot.ontology.shared
    found: dict[Address, set[str]] = {}
    for address, entry in snapshot.entries.items():
        if address.area == shared:
            continue
        for item in link_items(snapshot.ontology, entry):
            target = resolve(snapshot.ontology, snapshot.entries, address, item).target
            if target is not None and target.area == shared and target.layer == address.layer:
                found.setdefault(_top(target), set()).add(address.home)
    return found


def check_shared_users(snapshot: Snapshot, _source: Source | None = None) -> list[Finding]:
    """`shared-by-one`: a shared entry one area of its layer uses, with the move that fixes it."""
    return [
        Finding(
            Problem.SHARED_BY_ONE,
            snapshot.entries[address].path,
            f"only {home} uses it; the area {snapshot.ontology.shared} holds what two areas use: ogy move {address} {home}",
            address,
        )
        for address, homes in sorted(users(snapshot).items())
        if len(homes) == 1 and address in snapshot.entries and snapshot.kind_of(address).shape is not Shape.SINGLE  # not the area
        for home in homes
    ]
