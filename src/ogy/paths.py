"""Link paths: a kind names a route through typed links, used by staleness and by `requires` checks.

A path is a list of hops. `field` follows that link field forward (`field?key=a|b`: only to targets whose `key` is a or b),
`<-field` follows it backward (entries whose `field` points here; `<-field?key=a|b` only where the entry, or the list part
item that holds the link, has `key` a or b; `<-*` by any link field). The key `@kind` is answered by the address: `on?@kind=dependency`
keeps the targets that are dependencies, which no field of theirs says.
`^` goes to the entry's parent, `/kind` goes to the parts of that kind, and a final `=field` reads that field's values from
the entries reached. A final `=@id`, `=@address` or `=@fingerprint` is answered by the snapshot (keys, full addresses, or
the reached entries' own fingerprints, so a performer goes stale when the row it performs changes).

A part kind's `input: {"^": content}` is the path `^` then the parent's content (a row reads its step).

Kind files write no paths for the build hash: the `input` a kind declares on its link fields (and on its common fields and
parts, `Kind.input`) and its reverse `input_from` are read as such paths (`inputs`, `inputs_from`).
"""

from typing import TYPE_CHECKING

from ogy.hops import ANY_FIELD, BACK, PARENT, PARTS, VALUE
from ogy.kinds import Holds, Input, Kind, Picked, Unread, where
from ogy.links import link_items, resolve
lazy from ogy.ontology import Ontology

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from ogy.model import Address, Entry

DERIVED = "=@"
KIND = "@kind"  # the filter key a hop's `?@kind=a|b` names: the kind of the entry, from its address
ID, ADDRESS, CONTENT = DERIVED + "id", DERIVED + "address", DERIVED + "fingerprint"

type Hops = tuple[str, ...]


def kept(address: Address, fields: Mapping[str, object], key: str, wanted: frozenset[str] | None) -> bool:
    """Whether a hop's `?key=a|b` keeps the entry at `address` (or the list part item it holds, `fields`)."""
    return wanted is None or (address.kind if key == KIND else fields.get(key)) in wanted


def _input(start: Hops, given: Input | Picked | Unread | None) -> list[Hops]:
    if isinstance(given, Picked):
        return [(*start, VALUE + field) for field in given.fields] + [(*start, PARTS + part, ID) for part in given.parts]
    return [] if isinstance(given, Unread) or given in (None, Input.NONE) else [(*start, ADDRESS if given is Input.ADDRESS else CONTENT)]


def inputs(ontology: Ontology, kind: Kind) -> list[Hops]:
    """The paths the build hash of an entry of `kind` reads: the kind's `input` of common fields and parts first, in its order,
    then the `input` of each field (common, then the kind's own) in the order declared, then the `input` of each link field of a
    `holds: list` part (an effect's `on`: the links of a list part are links of the row that holds it). Undeclared is `none`."""
    parts = {part.kind for part in ontology.parts_of(kind.kind)} - set(ontology.specs(kind))
    given = {**kind.input, **{name: spec.input for name, spec in ontology.specs(kind).items() if name not in kind.input}}
    found = [path for name, value in given.items() for path in _input((PARTS + name,) if name in parts else (name,), value)]
    listed = [
        (name, spec.input)
        for part in ontology.parts_of(kind.kind)
        if part.holding is Holds.LIST
        for name, spec in part.fields.items()
        if name not in given
    ]
    return found + [path for name, value in listed for path in _input((name,), value)]


def inputs_from(kind: Kind) -> list[Hops]:
    """The reverse paths of the kind's `input_from`: the picked fields, and with `address` the addresses, of the entries that link to
    it by each field named."""
    return [
        *((BACK + name, VALUE + field) for name, picked in kind.input_from.items() for field in picked.fields),
        *((BACK + name, ADDRESS) for name, picked in kind.input_from.items() if picked.address),
    ]


class LinkIndex:
    """Forward and backward links of one set of entries, by field."""

    def __init__(self, ontology: Ontology, entries: Mapping[Address, Entry]) -> None:
        self.entries = entries
        self._forward: dict[tuple[Address, str], set[Address]] = {}
        self._backward: dict[tuple[Address, str], list[tuple[Address, Mapping[str, object]]]] = {}
        self._into: dict[Address, set[Address]] = {}
        self._parts: dict[tuple[Address, str], set[Address]] = {}
        for address, entry in entries.items():
            parent = address.parent()
            if parent is not None and parent in entries:
                self._parts.setdefault((parent, address.kind), set()).add(address)
            for item in link_items(ontology, entry):
                target = resolve(ontology, entries, address, item).target
                if target is not None:
                    self._forward.setdefault((address, item.field), set()).add(target)
                    holder = item.item if item.item is not None else entry.fields
                    self._backward.setdefault((target, item.field), []).append((address, holder))
                    self._into.setdefault(target, set()).add(address)

    def forward(self, address: Address, field: str) -> set[Address]:
        return self._forward.get((address, field), set())

    def backward(self, address: Address, field: str) -> set[Address]:
        """The entries whose `field` points here; `field?key=a|b`: only those links whose holder (the entry, or the list part
        item that holds the link) has `key` a or b."""
        if field == ANY_FIELD:
            return set(self._into.get(address, set()))
        name, key, wanted = where(field)
        return {source for source, holder in self._backward.get((address, name), []) if kept(source, holder, key, wanted)}

    def onward(self, address: Address, hop: str) -> set[Address]:
        """The targets of the link field `hop` names; `field?key=a|b`: only targets whose `key` is a or b."""
        name, key, wanted = where(hop)
        return {target for target in self.forward(address, name) if kept(target, self.entries[target].fields, key, wanted)}

    def parts(self, address: Address, kind: str) -> list[Address]:
        """The parts of one kind, sorted."""
        return sorted(self._parts.get((address, kind), set()))

    def walk(self, start: Address, hops: Sequence[str]) -> tuple[set[Address], list[object]]:
        """The entries a path reaches, and the values of a final `=field` hop (sorted by entry)."""
        current = {start}
        values: list[object] = []
        for hop in hops:
            if hop.startswith(DERIVED):
                break
            if hop.startswith(PARTS):
                current = {part for address in current for part in self.parts(address, hop[len(PARTS) :])}
            elif hop.startswith(VALUE):
                values.extend(self.entries[address].fields.get(hop[1:]) for address in sorted(current))
                break
            elif hop == PARENT:
                current = {parent for address in current if (parent := address.parent()) is not None and parent in self.entries}
            elif hop.startswith(BACK):
                current = {source for address in current for source in self.backward(address, hop[len(BACK) :])}
            else:
                current = {target for address in current for target in self.onward(address, hop)}
        return current, values
