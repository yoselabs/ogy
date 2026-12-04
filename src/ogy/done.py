"""Done, computed over built lines (decision software/ontology/decision/done-is-rolled-up, answered computed-over-lines; design card 3).

One function decides it. A tracked entry is current when it has a line that reads (not of the old format), the line says what the
entry is now (`built.moved` finds nothing), and no piece of work is owed on it. An entry, and a capability, workflow or goal rolled up
from its parts, is done only when it has at least one tracked part and every tracked part is current. The tracked parts of an entry
are itself, the tracked entries below it by address (a workflow's steps and rows), and, for a reason kind, the parts of what follows
from it (`marks.followers`: a goal's capabilities, a capability's workflows). A line written without a run (`how: baseline`) counts as
current, apart: the entry reads "done, k never checked". An entry whose state is unknown (a line of the old format, nothing tracked
under it) is never done. Nothing else in the program decides done: `ogy status` and the brief read it from here.

Built here: decision software/ontology/decision/done-is-rolled-up.
"""

from collections import defaultdict
from dataclasses import dataclass
from typing import TYPE_CHECKING

from ogy import built
from ogy.marks import followers

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping

    from ogy.receipts import Work
    from ogy.snapshot import Snapshot
lazy from ogy.model import Address

ROLLED = ("goal", "capability", "workflow")  # the kinds whose done prints (decision done-is-rolled-up)

__all__ = ["Done", "Standing", "Tally", "tally"]


@dataclass(frozen=True)
class Done:
    """The standing of one entry: its tracked parts, how many are current, how many of those are baseline lines never checked, and each
    part that is not current with why (`open`, in address order)."""

    address: Address
    parts: int
    current: int
    unchecked: int
    open: tuple[tuple[Address, str], ...]

    @property
    def done(self) -> bool:
        return self.parts > 0 and not self.open

    @property
    def says(self) -> str:
        if not self.parts:
            return "nothing under it is tracked: not known to be done"
        if self.open:
            return f"{self.current} of {self.parts} tracked parts current; {len(self.open)} not"
        if self.unchecked:
            return f"done, {self.unchecked} of {self.parts} tracked parts never checked"
        return f"done, {self.parts} tracked parts current"


class Standing:
    """Done for the entries of one snapshot against its built record and the work left: each tracked entry is judged once."""

    def __init__(self, snapshot: Snapshot, record: Mapping[str, built.Line], work: Iterable[Work]) -> None:
        self._snapshot, self._record = snapshot, record
        self._children: dict[Address, list[Address]] = defaultdict(list)
        for address in sorted(snapshot.entries):
            if (parent := address.parent()) is not None:
                self._children[parent].append(address)
        self._owed: dict[Address, list[str]] = defaultdict(list)
        for item in work:
            if (home := self._home(item.address)) is not None:
                self._owed[home].append(str(item.status))
        self._state: dict[Address, str | None] = {}

    def _home(self, text: str) -> Address | None:
        """The tracked entry a piece of work is owed on: the entry, or for an address gone (removal work) the nearest tracked entry above
        it. Work on an entry that is not tracked is not a part of anything's done."""
        while text:
            found = self._snapshot.resolve(text)
            if found is not None and found in self._snapshot.entries:
                return found if self._snapshot.tracked(found) else None
            text = text.rpartition("/")[0]
        return None

    def _judged(self, address: Address) -> str | None:
        """Why a tracked entry is not current, else None (`baseline` is not a reason: see `unchecked`)."""
        if address not in self._state:
            self._state[address] = self._judge(address)
        return self._state[address]

    def _judge(self, address: Address) -> str | None:
        if owed := self._owed.get(address):
            return f"owes {', '.join(sorted(set(owed)))}"
        line = self._record.get(str(address))
        if line is None:
            return "no line"
        if line.legacy:
            return "line of the old format: state unknown (`ogy migrate`)"
        if names := built.moved(line, self._snapshot.parts(address)):
            return f"moved: {', '.join(names)}"
        if self._snapshot.kind_of(address).followed_by and not any(self._snapshot.tracked(at) for at in followers(self._snapshot, address)):
            return "nothing tracked follows it: a reason with no built follower is not done on its own line"
        return None

    def _units(self, address: Address) -> list[Address]:
        """The tracked parts of an entry, itself first, each once: it, the tracked entries below it, and the parts of what follows it."""
        seen: set[Address] = set()
        found: list[Address] = []
        queue = [address]
        while queue:
            at = queue.pop(0)
            if at in seen:
                continue
            seen.add(at)
            if self._snapshot.tracked(at):
                found.append(at)
            queue += [*self._children.get(at, ()), *followers(self._snapshot, at)]
        return found

    def of(self, address: Address) -> Done:
        units = self._units(address)
        open_ = tuple((at, why) for at in units if (why := self._judged(at)) is not None)
        closed = [at for at in units if self._judged(at) is None]
        unchecked = sum(1 for at in closed if self._record[str(at)].how == built.BASELINE)
        return Done(address, len(units), len(closed), unchecked, open_)


@dataclass(frozen=True)
class Tally:
    """How many entries of one rolled-up kind are done, and how many of those rest on baseline lines never checked."""

    kind: str
    done: int
    total: int
    unchecked: int

    def __str__(self) -> str:
        return f"{self.kind}: {self.done} of {self.total}" + (f", {self.unchecked} never checked" if self.unchecked else "")


def tally(
    snapshot: Snapshot, record: Mapping[str, built.Line], work: Iterable[Work], scope: Callable[[Address], bool]
) -> tuple[Tally, ...]:
    """Done per kind for the entries `scope` keeps: the three kinds the decision names (`ROLLED`). The work is the whole work left, not
    the scope's: a part of an entry may be owed outside it."""
    standing, kinds = Standing(snapshot, record, work), dict[str, list[Address]]()
    for kind in snapshot.ontology.kinds.values():
        if kind.kind in ROLLED:
            kinds[kind.kind] = [at for at in sorted(snapshot.entries) if at.kind == kind.kind and len(at.path) == 1 and scope(at)]
    found = {name: [standing.of(at) for at in at_kind] for name, at_kind in kinds.items()}
    return tuple(
        Tally(name, sum(d.done for d in each), len(each), sum(d.done and d.unchecked > 0 for d in each))
        for name, each in found.items()
        if each
    )
