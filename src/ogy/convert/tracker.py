"""Field accounting: a mapper takes the fields it converts; whatever stays is a loss, so none vanishes unseen."""

from __future__ import annotations

from dataclasses import dataclass, field

from ogy.convert.model import AWAITING, CONVERTED, LOST, PARTIAL, FieldRow, Loss, Note
from ogy.convert.rows import cut_row
from ogy.convert.track import TDict, decline, join, raw_items
lazy from ogy.v3.values import Value


def show(value: Value, limit: int = 160) -> str:
    text = " ".join(str(value).split())
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    return (cut.rsplit(" ", 1)[0] if " " in cut else cut) + " …"


@dataclass
class Sink:
    """Where every mapper reports: losses, notes and top-level field homes."""

    losses: list[Loss] = field(default_factory=list)
    notes: list[Note] = field(default_factory=list)
    fields: list[FieldRow] = field(default_factory=list)


class Tracker:
    """A v1 mapping read field by field. `take` converts, `wait` defers to phase 4b, `finish` loses the rest."""

    def __init__(self, data: dict[str, Value], address: str, kind: str, sink: Sink, path: str = "") -> None:
        self.data = data
        self.address = address
        self.kind = kind
        self.sink = sink
        self.path = path
        self.taken: dict[str, str] = {}

    def take(self, name: str, default: Value = None) -> Value:
        if name in self.data:
            self.taken.setdefault(name, CONVERTED)
        return self.data.get(name, default)

    def has(self, name: str) -> bool:
        return name in self.data

    def wait(self, *names: str) -> None:
        for name in names:
            if name in self.data:
                self.taken[name] = AWAITING
                if isinstance(self.data, TDict):
                    self.data.census.waiting.add(join(self.data.path, self.data.names.get(name, name)))

    def lose(self, name: str, why: str = "") -> None:
        """Count a field as lost although it was read, for a part of it that has no home."""
        if name in self.data:
            self.sink.losses.append(Loss(self.address, self.path + name, cut_row(self.kind, name, why), show(self.data[name])))
            self.taken[name] = LOST

    def partial(self, name: str, dropped: Value, why: str) -> None:
        """A field read but only in part kept: the dropped part is a loss by name, and the field is not counted converted."""
        if name in self.data and dropped:
            self.sink.losses.append(Loss(self.address, self.path + name, cut_row(self.kind, name, why), show(dropped)))
            self.taken[name] = PARTIAL

    def sub(self, name: str, kind: str, value: Value | None = None) -> Tracker:
        """A tracker over a nested mapping, consumed under `name`."""
        data = self.data.get(name) if value is None else value
        self.taken.setdefault(name, CONVERTED)
        if not isinstance(data, dict):
            decline(data)
        return Tracker(data if isinstance(data, dict) else {}, self.address, kind, self.sink, f"{self.path}{name}.")

    def finish(self, *, top: bool = False) -> None:
        nested = {loss.name.split(".")[0] for loss in self.sink.losses if loss.v1 == self.address and loss.name} if top else set()
        for name, value in raw_items(self.data):
            status = self.taken.get(name, LOST)
            if status == CONVERTED and name in nested:
                status = PARTIAL
            if status == LOST and name not in self.taken:
                self.sink.losses.append(Loss(self.address, self.path + name, cut_row(self.kind, name), show(value)))
            if top:
                self.sink.fields.append(FieldRow(self.address, name, status))
            elif status == AWAITING:
                self.sink.notes.append(Note(self.address, "awaiting phase 4b (owner decision)", self.path + name))
