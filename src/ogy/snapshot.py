"""A whole knowledge base at one commit: its ontology, its entries by address, and what reading them found.

Built here: decision software/ontology/decision/empty-input-adds-nothing."""

import dataclasses
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from content_digest import digest

from ogy.buildparts import own_hashes, plain
from ogy.built import Parts
from ogy.kindinput import Record
from ogy.kinds import Holds, Kind
from ogy.layout import BUILT_DIR, read_files
from ogy.meaning import meaning, notes
from ogy.model import Address, Entry, Finding, Problem, link_values, parse_address
from ogy.paths import LinkIndex, inputs, inputs_from
from ogy.reach import How, Read, Reader, index, passes, reads
from ogy.retype import Retype, applied, problems
lazy from ogy.ontology import Ontology
lazy from ogy.source import Source

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence
FINGERPRINT_LENGTH = 12


def kb_paths(listing: Iterable[str]) -> list[str]:
    """The files the entry reader accounts for: every file outside the tool-written `built/` record (a stray one is `bad-path`)."""
    return sorted(path for path in listing if path.split("/")[0] != BUILT_DIR)


def fingerprint(kind: Kind, entry: Entry, parts: Sequence[object] = ()) -> str:
    """A short hash of the entry's kind, its fields that are set and are not notes, and the content of its unkeyed parts.

    `src` and the other common fields are outside it, and so is a field the entry leaves unset: a kind that gains a field
    changes no fingerprint. What the built record compares is `Snapshot.parts` (one hash per field, per input), not this."""
    payload: dict[str, object] = {
        "kind": kind.kind,
        **{name: plain(entry.fields[name]) for name in meaning(kind.fields) if entry.fields.get(name) is not None},
    }
    if parts:
        payload["parts"] = list(parts)
    return digest(payload, length=FINGERPRINT_LENGTH)


@dataclass
class Snapshot:
    """Entries keyed by address. A duplicate keeps the first and is reported."""

    ontology: Ontology
    entries: dict[Address, Entry]
    findings: list[Finding]
    _links: LinkIndex | None = field(default=None, repr=False)
    _prints: dict[tuple[Address, str], str] = field(default_factory=dict, repr=False)
    _parts: dict[Address, Parts] = field(default_factory=dict, repr=False)
    _visiting: set[Address] = field(default_factory=set, repr=False)
    _cuts: int = field(default=0, repr=False)  # how many times a cycle was cut: a hash computed across a cut is never memoised
    _inputs: dict[str, list[tuple[str, ...]]] = field(default_factory=dict, repr=False)
    _reads: dict[Address, list[Read]] = field(default_factory=dict, repr=False)
    _readers: dict[Address, list[Reader]] | None = field(default=None, repr=False)
    _incoming: object | None = field(default=None, repr=False)  # `ogy.graph.incoming`'s map, built once: a snapshot never changes
    _decisions: Sequence[object] | None = field(
        default=None, repr=False
    )  # a list[settle.Decision] (a type snapshot cannot import), built once: a snapshot never changes

    @property
    def links(self) -> LinkIndex:
        if self._links is None:
            self._links = LinkIndex(self.ontology, self.entries)
        return self._links

    def kind_of(self, address: Address) -> Kind:
        kind = self.ontology.get(address.kind)
        if kind is None:
            raise KeyError(address.kind)
        return kind

    def sentence(self, address: Address) -> str | None:
        """What the entry says: the field its kind names as its sentence."""
        kind = self.kind_of(address)
        return self.entries[address].text(kind.sentence) if kind.sentence else None

    def name(self, address: Address) -> str:
        """The name a person reads: `title` when written, else the id with dashes as spaces
        (software/ontology/decision/entry-name, answered title-else-id)."""
        title = self.entries[address].text(self.ontology.roles.title)
        return title or (address.key or address.kind).replace("-", " ")

    def fingerprint(self, address: Address) -> str:
        """The meaning: the kind, the fields that are not notes and the unkeyed parts. Agreements, review cards and removed
        items hold it, so a new proof or a changed dependency never sends an entry back to the owner."""
        key = (address, "meaning")
        if key not in self._prints:
            self._prints[key] = fingerprint(self.kind_of(address), self.entries[address], self._unkeyed(address))
        return self._prints[key]

    def needs_proof(self, address: Address) -> bool:
        """The entry is work until built: its kind needs proof, or needs it of entries that hold the part it names."""
        given = self.kind_of(address).needs_proof
        if isinstance(given, bool):
            return given
        part = self.ontology.get(given.if_part)
        if part is not None and part.holding is Holds.LIST:
            return bool(self.entries[address].fields.get(part.key or ""))
        return bool(self.links.parts(address, given.if_part))

    def tracked(self, address: Address) -> bool:
        """The entry has a built line, or owes one: its kind needs proof of it, or says it is tracked as a proof, place, carried or
        reason kind (a record kind builds nothing; a kind that says nothing is untracked)."""
        tracked = self.kind_of(address).tracked
        return self.needs_proof(address) or (tracked is not None and not isinstance(tracked, Record))

    def agreed_print(self, address: Address) -> str:
        """What a person agrees to and a card shows: the fingerprint, with the fingerprints of the rows read with a step. A row
        that changes sends the entry back to the owner; an entry without rows keeps its plain fingerprint."""
        also: list[object] = [
            [str(row), self.fingerprint(row)] for name in sorted(self.ontology.rows()) for row in self.links.parts(address, name)
        ]
        meaning = self.fingerprint(address)
        return digest({"meaning": meaning, "with": also}, length=FINGERPRINT_LENGTH) if also else meaning

    def build_hash(self, address: Address, *, proofs: bool = True) -> str:
        """What the built record and work left compare, as one hash: `parts(address).digest()`. `proofs=False` is what reaches
        other entries along `=@fingerprint`: a delivery adding a proof upstream must not make everything downstream stale. A
        cycle contributes the key, and a hash computed across such a cut is returned but not memoised, so no hash depends on
        the order the entries are asked in."""
        if address in self._visiting:
            self._cuts += 1
            return address.key
        found = self.parts(address)
        return (found if proofs else dataclasses.replace(found, proved=False)).digest()

    def content_hash(self, address: Address) -> str:
        """What a reader of the entry reads of it (readers-are-rechecked): the entry's own fields, and, for a kind that is carried
        (no code unit of its own: it is built by what reads it), also what it reads, so a change passes through it to the reader
        beyond. An entry with a proof of its own stops the reading: it is rechecked by its own proof. A cycle contributes the key."""
        kind = self.kind_of(address)
        if not passes(kind):
            own = own_hashes(kind, self.entries[address], self._unkeyed(address))
            return digest(dict(sorted(own.items())), length=FINGERPRINT_LENGTH)
        if address in self._visiting:
            self._cuts += 1
            return address.key
        found = self.parts(address)
        return dataclasses.replace(found, proofs=(), proved=False).digest()

    def parts(self, address: Address) -> Parts:
        """What the entry is built from: one hash per field set (`own`, the fields that are not text notes and the unkeyed parts),
        one per input that reads something (`inputs`: the kind's `input` of its link fields, common fields and parts, with the
        links of list parts, and its reverse `input_from`), and its proof items. An input that reads nothing is left out, so a
        kind that gains a link field stales nothing. Memoised."""
        if address in self._parts:
            return self._parts[address]
        cuts = self._cuts
        self._visiting.add(address)
        try:
            kind = self.kind_of(address)
            read = {item.key: self._hash(item) for item in self.reads(address)}
            entry = self.entries[address]
            ids = tuple(sorted(set(link_values(entry.fields.get(self.ontology.roles.proof)))))
            found = Parts(own_hashes(kind, entry, self._unkeyed(address)), read, ids, kind.fingerprint.proofs)
        finally:
            self._visiting.discard(address)
        if self._cuts == cuts:
            self._parts[address] = found
        return found

    def _unkeyed(self, address: Address) -> list[object]:
        """The content of the `holds: list` and `holds: one` parts, notes left out: they have no fingerprint of their own."""
        found: list[object] = []
        for part in self.ontology.parts_of(address.kind):
            left = notes(part.fields)
            if part.holding is Holds.LIST:
                items = self.entries[address].fields.get(part.key or "")
                kept = (
                    [{k: v for k, v in item.items() if k not in left} if isinstance(item, dict) else item for item in items]
                    if isinstance(items, list)
                    else items
                )
                found.append([part.key, kept])
            elif part.holding is Holds.ONE and (one := address.part(part.kind)) in self.entries:
                found.append([part.key, {k: v for k, v in self.entries[one].fields.items() if k not in left}])
        return found

    def reads(self, address: Address) -> list[Read]:
        """What the entry reads, by the `input` of its kind (and its reverse `input_from`): one `Read` for each thing the declared paths
        find, keyed as its built line keys it (`ogy.reach`). Memoised."""
        if address not in self._reads:
            kind = self.kind_of(address)
            if kind.kind not in self._inputs:
                self._inputs[kind.kind] = [*inputs(self.ontology, kind), *inputs_from(kind)]
            self._reads[address] = [read for path in self._inputs[kind.kind] for read in reads(self.links, address, path)]
        return self._reads[address]

    def reader_index(self) -> dict[Address, list[Reader]]:
        """Who reads each entry (`ogy.marks.readers`): built once, a snapshot never changes."""
        if self._readers is None:
            self._readers = index({at: self.reads(at) for at in sorted(self.entries) if self.tracked(at)})
        return self._readers

    def _hash(self, read: Read) -> str:
        """What a read contributes to a build hash: the content of the entry read (`content_hash`), its address, or the values picked."""
        if read.how is How.CONTENT:
            return self.content_hash(read.targets[0])
        if read.how is How.ADDRESS:
            return digest(str(read.targets[0]), length=FINGERPRINT_LENGTH)
        return digest([plain(value) for value in read.values], length=FINGERPRINT_LENGTH)

    def parent(self, address: Address) -> Address | None:
        return address.parent()

    def resolve(self, text: str) -> Address | None:
        """Find an entry by its full address."""
        address = parse_address(text, self.ontology)
        return address if address in self.entries else None


def build(ontology: Ontology, files: dict[str, str]) -> Snapshot:
    """Read entry files into a snapshot. A file that still holds an old kind name is `needs-migration`; one at an old kind's
    path is not read (`ogy.retype`)."""
    work = Retype(ontology)
    found, findings = read_files(ontology, {rel: text for rel, text in files.items() if work.path(rel) == rel})
    findings += [Finding(Problem.NEEDS_MIGRATION, rel, why) for rel, why in sorted(problems(ontology, files).items())]
    entries: dict[Address, Entry] = {}
    for entry in found:
        if entry.address in entries:
            findings.append(Finding(Problem.DUPLICATE_ID, entry.path, f"also in {entries[entry.address].path}", entry.address))
            continue
        entries[entry.address] = entry
    return Snapshot(ontology, entries, findings)


def load(source: Source, ontology: Ontology, *, retyped: bool = False) -> Snapshot:
    """Every entry file of the knowledge base in one batch read; `retyped`: as `ogy migrate` renames the kinds (`ogy.retype`)."""
    files = source.read(kb_paths(source.listing()))
    return build(ontology, applied(ontology, files) if retyped else files)
