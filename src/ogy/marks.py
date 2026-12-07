"""What a change to an entry marks, and what a recheck waits for (change-detection-design 3.3, 3.4): made from `ogy.reach`, the one
owner of who reads whom (decisions software/ontology/decision/readers-are-rechecked, answered recheck-nearest-readers, and
satisfier-reaches-its-rule, answered holder-changed-rule-rechecked). A change marks the entry itself (one hand item) and its nearest
readers (a recheck each); it goes on only through a reader that is carried.

Built here: decision software/ontology/decision/readers-are-rechecked.
"""

from collections import deque
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from ogy import built
from ogy.hops import BACK
from ogy.reach import How, Reader, passes

if TYPE_CHECKING:
    from collections.abc import Collection, Iterable, Mapping

    from ogy.model import Address
    from ogy.snapshot import Snapshot

__all__ = ["Marked", "Reach", "builders", "caused", "followers", "origins", "reach", "readers", "waits_for"]


def readers(snapshot: Snapshot, address: Address) -> list[Reader]:
    """The tracked entries that read this one directly, by what their kind files declare, in address order."""
    return snapshot.reader_index().get(address, [])


@dataclass(frozen=True)
class Marked:
    """An entry a change marks for a recheck: `via` is the entry it read that carried the change to it, `carried` that the change goes
    on through it (it has no test or place of its own)."""

    address: Address
    via: Address
    key: str
    carried: bool


@dataclass(frozen=True)
class Reach:
    """What a change to one entry marks: the entry itself (the one hand item) and its nearest readers (a recheck each), nearest first.
    `followers`: for a reason kind, the entries that follow from it, which a mind re-reads (they are not rechecked)."""

    entry: Address
    rechecks: tuple[Marked, ...]
    followers: tuple[Address, ...] = ()

    @property
    def marked(self) -> frozenset[Address]:
        return frozenset(item.address for item in self.rechecks)

    def says(self, *, hand: bool, rechecks: int | None = None) -> str:
        """The first line of what a change marks, as `ogy impact` and the brief print it: the hand item (the entry is tracked) and the
        rechecks (`rechecks`: how many a change has caused now, else every one it would mark)."""
        rechecks = len(self.rechecks) if rechecks is None else rechecks
        return f"a change here marks: {int(hand)} hand item{'' if hand else 's'}, {rechecks} recheck{'' if rechecks == 1 else 's'}"

    @property
    def builders(self) -> tuple[Address, ...]:
        """The marked entries where the change stops: each has a test or a place of its own to be rechecked by."""
        return tuple(item.address for item in self.rechecks if not item.carried)


def _marked(reader: Reader, *, start: bool, fields: Collection[str] | None) -> bool:
    """Does a change of `fields` of the changed entry (none: any) move what this reader reads? Content: always. Picked fields: only from
    the changed entry, when one of them changed. An address read through a link back to the entry (`<-satisfies`): only from the changed
    entry, when that link field changed (the set of what links here is what it reads). Any other address read: never."""
    if reader.how is How.CONTENT:
        return True
    if not start:
        return False
    if reader.how is How.FIELDS:
        return fields is None or bool(set(reader.fields) & set(fields))
    first = reader.key.split(" ", 1)[0]
    return first.startswith(BACK) and (fields is None or first[len(BACK) :] in fields)


def followers(snapshot: Snapshot, address: Address) -> tuple[Address, ...]:
    """The entries that follow from a reason entry (its kind's `followed_by`): what a mind re-reads, and what a goal or a capability is
    done through (`ogy.done`). None for a kind that declares none."""
    kind = snapshot.kind_of(address)
    return tuple(sorted({found for hop in kind.followed_by for found in snapshot.links.backward(address, hop[len(BACK) :])}))


def reach(snapshot: Snapshot, address: Address, fields: Collection[str] | None = None) -> Reach:
    """What a change to the entry marks. `fields`: the fields that changed (none: any, so every reader of picked fields is marked).
    A reader that reads its content is marked; one that reads picked fields only when one of them changed; one that reads the addresses
    of what links back to the entry (`<-satisfies`) only when that link field changed. The change goes on only through a carried reader,
    to the readers of that reader's content, and stops at the first one that is not."""
    seen, found = {address}, list[Marked]()
    queue: deque[tuple[Address, bool, Collection[str] | None]] = deque([(address, True, fields)])
    if (whole := address.parent()) is not None and not address.key:  # a `holds: one` part is a field of what holds it (its own hash)
        seen.add(whole)
        queue.append((whole, True, None))
    while queue:
        at, start, changed = queue.popleft()
        for reader in readers(snapshot, at):
            if reader.address in seen or not _marked(reader, start=start, fields=changed):
                continue
            seen.add(reader.address)
            carried = passes(snapshot.kind_of(reader.address))
            found.append(Marked(reader.address, at, reader.key, carried))
            if carried:
                queue.append((reader.address, False, None))
    return Reach(address, tuple(found), followers(snapshot, address))


def builders(snapshot: Snapshot, address: Address) -> tuple[Address, ...]:
    """The nearest entries with a test or a place of their own that read this one, through carried entries: what builds a carried entry."""
    return reach(snapshot, address).builders


def caused(snapshot: Snapshot, record: Mapping[str, built.Line], address: Address) -> Reach:
    """What a change to this entry has marked now (decision product/inspection/decision/recheck-is-a-task, answered
    inside-the-change-task): nothing unless the entry's own line moved (it is a change); then the marked readers whose line holds only
    a moved input that waits for this entry (`waits_for`, the same walk a recheck row uses), so the change, the brief and the work
    list agree. A reader with no line is not one: a recheck that went red is deleted here, and its entry, now unbuilt, is a work item
    of its own. A recheck is listed under its change, never a work item of its own."""
    line = record.get(str(address))
    empty = Reach(address, (), followers(snapshot, address))
    if line is None or line.legacy or not built.owns(built.moved(line, snapshot.parts(address))):
        return empty
    found = []
    for item in reach(snapshot, address).rechecks:
        theirs = record.get(str(item.address))
        if theirs is None or theirs.legacy:
            continue
        names = built.moved(theirs, snapshot.parts(item.address))
        if not built.owns(names) and waits_for(snapshot, record, item.address, names) == str(address):
            found.append(item)
    return replace(empty, rechecks=tuple(found))


def origins(snapshot: Snapshot, address: Address, key: str) -> list[Address]:
    """The entries the key of an entry's built line reads: the address a key ends with, else (a key of picked fields) the entries
    that read now. A key whose entry is gone names none."""
    named = snapshot.resolve(key.rsplit(" ", 1)[-1])
    if named is not None:
        return [named]
    return sorted({target for read in snapshot.reads(address) if read.key == key for target in read.targets})


def waits_for(
    snapshot: Snapshot, state: Mapping[str, built.Line], address: Address, names: Iterable[str], seen: set[str] | None = None
) -> str | None:
    """What a recheck waits for (change-detection-design 3.4): the first entry the entry reads, through a key that moved (`names`), that
    has its own change not cleared in `state`, or that reads one that has, however far back. An origin with no line holds nobody back.
    The answer is the entry waited on at the end of the chain."""
    seen = set() if seen is None else seen
    for name in names:
        if not name.startswith("input."):
            continue
        for origin in origins(snapshot, address, name.removeprefix("input.")):
            line = state.get(str(origin))
            if line is None or line.legacy or str(origin) in seen:
                continue
            seen.add(str(origin))
            moved = built.moved(line, snapshot.parts(origin))
            if built.owns(moved):
                return str(origin)
            if deeper := waits_for(snapshot, state, origin, moved, seen):
                return deeper
    return None
