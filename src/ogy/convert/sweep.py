"""The final sweep: every raw leaf of every v1 entry and ledger item is read, listed as a loss or a deferral, or named unaccounted."""

from __future__ import annotations

from ogy.convert.model import CONVERTED, PARTIAL, FieldRow, Loss
from ogy.convert.track import Census, covers, leaves
from ogy.convert.tracker import show
lazy from ogy.convert.tracker import Sink
lazy from ogy.v3.values import Value

UNACCOUNTED = "unaccounted: no mapper read this value and no loss row or deferral lists it"
PART_SCOPES = {"options", "steps", "outcomes"}


def names_of(path: str, prefix: str, renamed: dict[str, str]) -> list[str]:
    """The path of a raw leaf, and the names a mapper working on a removed part may have given it."""
    if not prefix or not path.startswith(prefix):
        return [path]
    rel = path.removeprefix(prefix)
    head, dot, tail = rel.partition(".")
    return [path, f"{renamed.get(head, head)}{dot}{tail}"]


def reach(done: str) -> list[str]:
    """A recorded loss or deferral path, and the same path without the `options.<key>.` of the part it was recorded under."""
    head = done.split(".", 2)
    return [done, head[2]] if len(head) == 3 and head[0] in PART_SCOPES else [done]


def sweep_value(
    address: str,
    data: dict[str, Value],
    census: Census,
    sink: Sink,
    *,
    top_fields: bool,
    prefix: str = "",
    renamed: dict[str, str] | None = None,
) -> int:
    """Name every leaf of `data` that nobody consumed; a top-level field that held one is no longer counted converted."""
    listed = [loss.name for loss in sink.losses if loss.v1 == address]
    if "" in listed:
        return 0
    recorded = [name for done in (*listed, *census.waiting) if done for name in (reach(done) if prefix else [done])]
    found = 0
    for path, raw in leaves(data).items():
        if path in census.read or any(covers(done, name) for done in recorded for name in names_of(path, prefix, renamed or {})):
            continue
        sink.losses.append(Loss(address, path, UNACCOUNTED, show(raw)))
        found += 1
        if top_fields:
            name = path.split(".")[0].split("[")[0]
            sink.fields[:] = [
                FieldRow(row.v1, row.name, PARTIAL) if (row.v1, row.name, row.status) == (address, name, CONVERTED) else row
                for row in sink.fields
            ]
    return found
